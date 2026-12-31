"""`bitabu clashes`: where the work in this checkout and unfinished work elsewhere change the same lines.

Two chats may work in one file without touching each other: what clashes is the lines. Each side is compared with the
commit both started from (`git diff -U0` against the merge base), for every other worktree of this machine, with its
uncommitted changes, and every branch git knows here that is not merged. Nothing is fetched and the graph is not used.
"""
from __future__ import annotations

import re
import subprocess
import time
from dataclasses import dataclass
from pathlib import Path

HUNK = re.compile(r"^@@ -(\d+)(?:,(\d+))? \+")
DAYS = 30                        # a branch with no commit for this long is not work in progress


@dataclass
class Clash:
    where: str
    file: str                    # the path at the common commit
    lines: list[tuple[int, int]]  # first and last line at the common commit
    base: str


def _git(repo: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, encoding="utf-8",
                          errors="replace").stdout


def changed_lines(repo: Path, *args: str) -> dict[str, list[tuple[int, int]]]:
    """file -> the [first, last] lines of the old side each change replaces; an insertion counts as the lines around it."""
    out: dict[str, list[tuple[int, int]]] = {}
    file, header = "", False
    for line in _git(repo, "-c", "core.quotepath=off", "diff", "-U0", "-M", "--no-color", "--no-ext-diff",
                     "--src-prefix=a/", "--dst-prefix=b/", *args, "--").splitlines():
        if line.startswith("diff --git "):
            file, header = "", True
        elif header and line.startswith("--- "):
            file = "" if line == "--- /dev/null" else line[6:].rstrip("\t")
        elif m := HUNK.match(line):
            header = False
            first, count = int(m.group(1)), int(m.group(2) or 1)
            if file:
                out.setdefault(file, []).append((first, first + count - 1) if count else (first, first + 1))
    return out


def _others(repo: Path) -> list[tuple[str, str, Path | None]]:
    """(name, commit, worktree or None): other worktrees first, then branches no worktree has checked out."""
    here = Path(_git(repo, "rev-parse", "--show-toplevel").strip()).resolve()
    found, taken = [], set()
    own = _git(repo, "symbolic-ref", "-q", "--short", "HEAD").strip()
    for block in _git(repo, "worktree", "list", "--porcelain").split("\n\n"):
        info = dict(line.partition(" ")[::2] for line in block.splitlines())
        if "HEAD" not in info or "prunable" in info or "bare" in info:
            continue
        branch = info.get("branch", "").removeprefix("refs/heads/")
        taken.add(branch)
        path = Path(info["worktree"])
        if path.resolve() != here and path.is_dir():
            found.append((f"worktree {path.name}" + (f" ({branch})" if branch else ""), info["HEAD"], path))
    taken.add(own)
    shas = {sha for _, sha, _ in found}
    for line in _git(repo, "for-each-ref", "--format=%(objectname)%09%(committerdate:unix)%09%(refname)", "refs/heads",
                     "refs/remotes").splitlines():
        sha, date, ref = line.split("\t")
        name = ref.removeprefix("refs/heads/") if ref.startswith("refs/heads/") else ref.removeprefix("refs/remotes/")
        plain = name if ref.startswith("refs/heads/") else name.partition("/")[2]
        if plain in taken or plain == "HEAD" or sha in shas or time.time() - int(date) > DAYS * 86400:
            continue
        shas.add(sha)
        found.append((f"branch {name}", sha, None))
    return found


def find(repo: Path) -> tuple[list[Clash], int]:
    """(the clashes, how many other places were compared)."""
    found, compared = [], 0
    for name, sha, tree in _others(repo):
        base = _git(repo, "merge-base", "HEAD", sha).strip()
        if not base or (base == sha and tree is None):       # merged already
            continue
        compared += 1
        theirs = changed_lines(tree, base) if tree else changed_lines(repo, base, sha)
        if not theirs:
            continue
        ours = changed_lines(repo, base)
        for file in sorted(ours.keys() & theirs.keys()):
            # lines next to each other conflict too when git merges them
            both = sorted({(max(a, c), max(min(b, d), max(a, c))) for a, b in ours[file] for c, d in theirs[file]
                           if a <= d + 1 and c <= b + 1})
            if both:
                found.append(Clash(name, file, both, base))
    return found, compared


def format_clashes(found: list[Clash], compared: int) -> str:
    if not compared:
        return "No other worktree or unmerged branch to compare with (branches as last fetched)."
    if not found:
        return f"No clash: compared with {compared} other worktree{'' if compared == 1 else 's'} or branches."
    out = ["The same lines are changed here and in unfinished work elsewhere (line numbers at the commit both started "
           "from):"]
    for c in found:
        spans = ", ".join(str(a) if a == b else f"{a}-{b}" for a, b in c.lines[:6])
        more = f" (+{len(c.lines) - 6} more)" if len(c.lines) > 6 else ""
        out.append(f"- {c.file}:{spans}{more} — {c.where}, since {c.base[:7]}")
    return "\n".join(out)
