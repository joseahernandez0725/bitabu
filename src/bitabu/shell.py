"""What a shell command writes: agents also change files with `sed -i`, `>` or a short script, not only with their edit
tools, and the board has to know.

Two looks, because neither is enough alone:

- before it runs, `targets` reads the command for the files it names and is about to write. A guess from the text: it
  sees the usual ways of writing, so the command can be stopped once, as an edit is. What it misses, the second look sees.
- after it ran, `changed` compares git's list of modified files with the one kept just before (`remember`). A fact, not
  a guess: whatever the command was, those are the files the chat now holds.

Files git ignores are never counted. The list kept before a command lives in `<git-common-dir>/bitabu/shell.json`, by
path and time stamp; the command itself, which may hold a password, is never written down.
"""
from __future__ import annotations

import glob
import os
import re
import shlex
import subprocess
import time
from pathlib import Path

from . import coord

MOST = 200                       # a command that changes more files than this is a generator or a checkout: not held
RUNNING = 10 * 60                # a command remembered longer ago than this is no longer taken as running
KEPT = 60 * 60

HEREDOC = re.compile(r"<<-?[ \t]*(['\"]?)(\w+)\1([^\n]*)\n(.*?)(?:^[ \t]*\2[ \t]*$|\Z)", re.S | re.M)
SCRIPT_WRITES = re.compile(r"""\bopen\([^)\n]*,\s*(?:mode\s*=\s*)?['"][rbt]*[wax+]|write_text|write_bytes|\.replace\(\s*\w+\s*\)|"""
                           r"""os\.(?:replace|rename|remove|unlink)|\.unlink\(|shutil\.|writeFile|appendFile|"""
                           r"""renameSync|rmSync|unlinkSync|File\.write""")
QUOTED = re.compile(r"""['"]([^'"\n]{1,300})['"]""")
OPERATORS = {";", "&&", "||", "|", "&", "|&", "(", ")", "\n"}
SCRIPTERS = re.compile(r"^(?:python[\d.]*|node|ruby|perl|bun|deno)$")
MARKED = ";&|()<>\n"                # what the shell reads as an operator, unless it is quoted
MARKS = {c: chr(0xE000 + i) for i, c in enumerate(MARKED)}       # a quoted one, while the words are told apart
UNMARK = {ord(m): c for c, m in MARKS.items()}
PREFIXES = {"sudo", "env", "time", "nohup", "command", "exec", "then", "do", "else", "if", "while", "{", "!"}


# --------------------------------------------------------------------------- before: what the command names
def targets(root: Path, cwd: Path, command: str) -> tuple[list[str], bool]:
    """(the repository's files and folders the command is about to write, does it throw away uncommitted work in the
    whole checkout). Paths are relative to the root; a new file counts too."""
    root, base = root.resolve(), cwd.resolve()
    found: dict[str, None] = {}
    whole = False
    bodies = [m.group(4) for m in HEREDOC.finditer(command)]
    text = HEREDOC.sub(lambda m: m.group(3) + "\n", command)

    def add(word: str, exists: bool = False) -> None:
        if "$" in word or "`" in word:          # a variable: its value is not known here
            return
        path = Path(os.path.expanduser(word))
        path = path if path.is_absolute() else base / path
        hits = [Path(p) for p in glob.glob(str(path))[:MOST]] if re.search(r"[*?\[]", word) else [path]
        for p in hits:
            if exists and not p.exists():
                continue
            try:
                rel = Path(os.path.relpath(p.resolve(), root)).as_posix()
            except (OSError, ValueError):       # a name too long, or another drive on Windows
                continue
            if rel != "." and not rel.startswith("..") and rel.split("/")[0] != ".git":
                found[rel] = None

    def script(body: str) -> None:
        if SCRIPT_WRITES.search(body):
            for word in QUOTED.findall(body):
                if re.search(r"[./]", word) and "*" not in word:
                    try:
                        add(word, exists=True)
                    except (OSError, ValueError):
                        pass

    for words in _commands(text):
        words, outputs = ([w.translate(UNMARK) for w in part] for part in _redirects(words))
        for w in outputs:
            add(w)
        while words and (words[0] in PREFIXES or re.match(r"^\w+=", words[0])):
            words = words[1:]
        if not words:
            continue
        name, args = os.path.basename(words[0]), words[1:]
        plain = [a for a in args if not a.startswith("-")]
        if name == "cd" and plain:
            base = Path(os.path.normpath(base / os.path.expanduser(plain[0])))
        elif name == "sed" and any(re.match(r"^(-[nErsuz]*i|--in-place)", a) for a in args):
            for a in plain:
                add(a, exists=True)
        elif name == "perl" and any(re.match(r"^-\w*i", a) for a in args):
            for a in plain:
                add(a, exists=True)
        elif name in ("tee", "rm", "mv", "truncate"):
            for a in plain:
                add(a, exists=name not in ("tee", "mv"))
        elif name in ("cp", "install", "rsync") and len(plain) > 1:
            dest = Path(os.path.expanduser(plain[-1]))
            if (dest if dest.is_absolute() else base / dest).is_dir():
                for a in plain[:-1]:            # into a folder: the files that will be written there
                    add(str(dest / os.path.basename(a.rstrip("/"))))
            else:
                add(plain[-1])
        elif name == "git" and plain:
            rest = plain[1:]
            if plain[0] in ("checkout", "restore", "rm", "mv"):
                if "--staged" in args and "--worktree" not in args:
                    continue
                if any(a in (".", ":/") for a in rest):
                    whole = True
                for a in rest:
                    add(a, exists=True)
            elif plain[0] == "reset" and "--hard" in args:
                whole = True
            elif plain[0] == "clean" and any(re.match(r"^(-\w*f|--force)", a) for a in args):
                whole = True
            elif plain[0] == "stash" and (not rest or rest[0] in ("push", "save")):
                whole = True
        if SCRIPTERS.match(name):
            for flag, body in zip(args, args[1:]):
                if flag in ("-c", "-e"):
                    script(body)
    for body in bodies:
        script(body)
    return _not_ignored(root, list(found)), whole


def _mark_quoted(text: str) -> str:
    """The same text with its quoted operators marked (`grep '>' file` writes nothing) and its comments left out."""
    out, quote, i = [], "", 0
    while i < len(text):
        c = text[i]
        if c == "\\" and quote != "'" and i + 1 < len(text):
            out.append(c + MARKS.get(text[i + 1], text[i + 1]) if text[i + 1] != "\n" else " ")
            i += 2
            continue
        if quote:
            quote = "" if c == quote else quote
            out.append(MARKS.get(c, c))
        elif c == "#" and (i == 0 or text[i - 1] in " \t\n;&|()"):
            i = text.find("\n", i)
            if i < 0:
                break
            continue
        else:
            quote = c if c in "'\"" else ""
            out.append(c)
        i += 1
    return "".join(out)


def _commands(text: str) -> list[list[str]]:
    """The simple commands of a line, as lists of words, quoted operators still marked; [] when the shell's quoting cannot be read."""
    lex = shlex.shlex(_mark_quoted(text).replace("\n", " ; "), posix=True, punctuation_chars=True)
    lex.whitespace_split = True
    lex.commenters = ""
    out: list[list[str]] = [[]]
    try:
        for word in lex:
            if word in OPERATORS or (word and set(word) <= set(";&|()")):
                out.append([])
            else:
                out[-1].append(word)
    except ValueError:
        return []
    return [c for c in out if c]


def _redirects(words: list[str]) -> tuple[list[str], list[str]]:
    """The words without their redirections, and the files those write (`2>&1` and /dev/null are none)."""
    kept, outputs, i = [], [], 0
    while i < len(words):
        w = words[i]
        if w and set(w) <= set("<>&|") and ("<" in w or ">" in w):
            if kept and kept[-1].isdigit():      # 2> file: the 2 is not an argument
                kept.pop()
            target = words[i + 1] if i + 1 < len(words) else ""
            if ">" in w and target and not (w.endswith("&") and (target.isdigit() or target == "-")) \
                    and not target.startswith("/dev/"):
                outputs.append(target)
            i += 2
            continue
        kept.append(w)
        i += 1
    return kept, outputs


def _not_ignored(root: Path, files: list[str]) -> list[str]:
    if not files:
        return []
    out = subprocess.run(["git", "-C", str(root), "check-ignore", "-z", "--stdin"], input="\0".join(files),
                         capture_output=True, text=True, encoding="utf-8", errors="replace").stdout
    ignored = set(out.split("\0"))
    return [f for f in files if f not in ignored]


# --------------------------------------------------------------------------- after: what git says changed
def dirty(root: Path) -> list[str] | None:
    """The files git lists as modified, deleted or new, by path; None when git does not answer in time."""
    try:
        out = subprocess.run(["git", "-C", str(root), "--no-optional-locks", "status", "--porcelain", "-z", "-uall",
                              "--no-renames"], capture_output=True, text=True, encoding="utf-8",
                             errors="surrogateescape", timeout=4)
    except subprocess.TimeoutExpired:
        return None
    return [e[3:] for e in out.stdout.split("\0") if len(e) > 3] if out.returncode == 0 else None


def _stamp(root: Path, file: str) -> list | None:
    """[when it last changed, its size]; None when it is not there. The later of the two times: a copy that keeps the
    old modification time (`cp -p`) still moves the other one."""
    try:
        s = os.stat(root / file)
    except (OSError, ValueError):
        return None
    return [max(s.st_mtime, s.st_ctime), s.st_size]


def _store(root: Path) -> Path:
    return coord.store_path(root).with_name("shell.json")


def remember(root: Path, session: str, call: str) -> None:
    """Keep what is modified right before a command runs."""
    at = time.time()
    files = dirty(root)
    if files is None:
        return
    with coord.locked(root, path=_store(root)) as data:
        for k in [k for k, v in data.items() if at - v["at"] > KEPT]:
            del data[k]
        data[f"{session}|{call}"] = {"session": session, "root": root.resolve().as_posix(), "at": at,
                                     "files": {f: _stamp(root, f) for f in files if _text(f)}}


def _text(file: str) -> bool:
    try:
        file.encode("utf-8")
        return True
    except UnicodeEncodeError:       # a file name that is not UTF-8 cannot be written to the board
        return False


def changed(root: Path, session: str, call: str, command: str) -> list[str]:
    """The files the command changed, compared with what `remember` kept. Leaves out what another chat wrote
    meanwhile; when another chat's command was running in this checkout too, only the files this command names count."""
    here = root.resolve().as_posix()
    now = time.time()
    with coord.locked(root, path=_store(root)) as data:
        before = data.pop(f"{session}|{call}", None)
        shared = any(v["session"] != session and v["root"] == here and now - v["at"] < RUNNING for v in data.values())
    if not before:
        return []
    files = dirty(root)
    if files is None:
        return []
    kept = before["files"]
    out = [f for f in dict.fromkeys([*kept, *files]) if _text(f) and _moved(kept, f, _stamp(root, f), before["at"])]
    writes = coord.load(root).get("writes", {})

    def anothers(file: str) -> bool:
        w = writes.get(coord._file_key(root, file))
        return bool(w) and w["session"] != session and w["at"] >= before["at"]

    out = [f for f in out if not anothers(f) and (not shared or os.path.basename(f) in command)]
    return out if len(out) <= MOST else []


def _moved(kept: dict, file: str, stamp: list | None, at: float) -> bool:
    if file in kept:
        return stamp != kept[file]
    return stamp is None or stamp[0] >= at       # it was as committed; after `git reset --soft` it is listed, not changed


def forget(root: Path, session: str) -> None:
    if _store(root).exists():
        with coord.locked(root, path=_store(root)) as data:
            for k in [k for k, v in data.items() if v["session"] == session]:
                del data[k]
