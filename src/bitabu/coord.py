"""Pillar 3: chats working at the same time see each other.

A session is one chat on one machine. Sessions and claims live in the repository's
git common dir (`<git-common-dir>/bitabu/sessions.json`), so every chat on this
machine sees them, also when each chat works in its own git worktree, and nothing
is committed. A claim is a warning, not a lock: another chat may still edit the
file, but the person is asked first.

Two machines do not see each other's claims (they learn from git and the log).
"""
from __future__ import annotations

import json
import os
import subprocess
import time
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path

from .writer import machine_name, normalize_path

STALE_AFTER = 30 * 60          # a session silent for 30 minutes no longer holds anything
QUIET_AFTER = 10 * 60          # a session silent for 10 minutes that holds files is pointed out on the board
ACK_WINDOW = 10 * 60           # after a warning, the same edit goes through for 10 minutes
WRITES_KEPT = 24 * 60 * 60     # how long the board remembers who wrote a file last
EDIT_LEASE = "editing"         # the task name of a claim taken just by editing a file


def store_path(repo: Path) -> Path:
    out = subprocess.run(["git", "-C", str(repo), "rev-parse", "--git-common-dir"],
                         capture_output=True, text=True, encoding="utf-8").stdout.strip()
    common = Path(out) if out else repo / ".git"
    if not common.is_absolute():
        common = (repo / common).resolve()
    return common / "bitabu" / "sessions.json"


@contextmanager
def locked(repo: Path, timeout: float = 5.0, path: Path | None = None):
    """Read-modify-write under a lock file: several chats' hooks may run at once. The board by default; `path`
    names another JSON file beside it (since_last_sync's marks), read as a plain dict."""
    board = path is None
    path = store_path(repo) if board else path
    path.parent.mkdir(parents=True, exist_ok=True)
    lock = path.with_suffix(".lock")
    deadline = time.monotonic() + timeout
    while True:
        try:
            fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            break
        except (FileExistsError, PermissionError):
            # Windows answers PermissionError while another process is deleting the lock file
            try:
                if time.time() - lock.stat().st_mtime > 30:   # left behind by a killed process
                    lock.unlink()
                    continue
            except FileNotFoundError:
                continue
            if time.monotonic() > deadline:
                raise TimeoutError(f"{lock} is held by another process")
            time.sleep(0.02)
    try:
        if board:
            data = load(repo)
        else:
            data = read_json(path)
        yield data
        tmp = path.with_suffix(".tmp")
        tmp.write_text(json.dumps(data, indent=1, ensure_ascii=False), encoding="utf-8")
        os.replace(tmp, path)
    finally:
        os.close(fd)
        try:
            lock.unlink()
        except FileNotFoundError:
            pass


def load(repo: Path) -> dict:
    path = store_path(repo)
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        data = {}
    data.setdefault("sessions", {})
    data.setdefault("claims", [])
    return data


def read_json(path: Path) -> dict:
    """A JSON file beside the board; {} when it is missing or broken."""
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        return {}


def _now() -> float:
    return time.time()


def short(session: str) -> str:
    """The first 8 characters of an agent's session id; names chosen by people (cli-…) stay whole."""
    return session if session.startswith(("cli-", "mcp-")) else session[:8]


def label(data: dict, session: str) -> str:
    s = data["sessions"].get(session, {})
    name = s.get("name") or f"chat {short(session)}"
    return f"{name} on {s.get('machine', '?')}"


def alive(data: dict, session: str, now: float | None = None) -> bool:
    s = data["sessions"].get(session)
    return bool(s) and not s.get("ended") and (now or _now()) - s.get("seen", 0) < STALE_AFTER


# --------------------------------------------------------------------------- sessions
def start(repo: Path, session: str, cwd: str = "", name: str = "") -> dict:
    with locked(repo) as data:
        s = data["sessions"].setdefault(session, {"started": _now()})
        s.update({"machine": machine_name(), "cwd": cwd or str(repo), "seen": _now(), "ended": None})
        if name:
            s["name"] = name
        return dict(s)


def seen(repo: Path, session: str) -> None:
    with locked(repo) as data:
        s = data["sessions"].setdefault(session, {"started": _now(), "machine": machine_name()})
        s["seen"], s["ended"] = _now(), None


def end(repo: Path, session: str) -> list[dict]:
    """The chat closed: its claims are released and returned (for the hand-over)."""
    with locked(repo) as data:
        mine = [c for c in data["claims"] if c["session"] == session]
        data["claims"] = [c for c in data["claims"] if c["session"] != session]
        if session in data["sessions"]:
            data["sessions"][session]["ended"] = _now()
            data["sessions"][session].pop("read", None)
        return mine


# --------------------------------------------------------------------------- claims
def covers(claimed: str, file: str) -> bool:
    """A claim on a folder covers every file under it, also the ones not created yet (no file has files under it, so
    the path alone is enough: `core` and `core/` are the same claim)."""
    return claimed == file or file.startswith(claimed.rstrip("/") + "/")


def claim_path(repo: Path, path: str) -> str:
    """Repo-relative, with a final / when it is a folder."""
    path = normalize_path(path)
    return path + "/" if path and not path.endswith("/") and (repo / path).is_dir() else path


def claim(repo: Path, session: str, task: str, files: list[str], title: str = "",
          coupled: list[tuple[str, int]] | None = None, stage: str = "") -> list[dict]:
    """Take files for a task (a spec task key, with its title, or a few words). Returns the conflicts with other
    live chats (the claim is made anyway). `coupled`: files that usually change with the task's, kept with the
    chat so the board can compare them without opening the graph. `stage`: the open stage, whose closing lets the
    claim go."""
    files = [f for f in (claim_path(repo, f) for f in files) if f]
    with locked(repo) as data:
        now = _now()
        s = data["sessions"].setdefault(session, {"started": now, "machine": machine_name()})
        if coupled is not None:
            s.setdefault("coupled", {})[task] = [[normalize_path(f), n] for f, n in coupled]
        if s.get("ended"):                   # a session that left the board comes back as a new one
            s["started"] = now
        s["seen"], s["ended"] = now, None
        conflicts = [c for c in data["claims"] if c["session"] != session and alive(data, c["session"], now)
                     and any(covers(c["file"], f) or covers(f, c["file"]) for f in files)]
        for f in files:
            mine = [c for c in data["claims"] if c["session"] == session]
            existing = next((c for c in mine if c["file"] == f), None)
            if not existing and task == EDIT_LEASE:   # a file under a folder it holds is held already
                existing = next((c for c in mine if covers(c["file"], f)), None)
            if existing:
                if task != EDIT_LEASE:       # a named task replaces a plain "editing" lease, never the reverse
                    existing.update(task=task, title=title, stage=stage)
                existing["at"] = now
            else:
                data["claims"].append({"session": session, "file": f, "task": task, "title": title,
                                       "stage": stage, "since": now, "at": now})
        return [dict(c, who=label(data, c["session"])) for c in conflicts]


def release(repo: Path, session: str, files: list[str] | None = None) -> int:
    files = [normalize_path(f).rstrip("/") for f in files] if files else None
    with locked(repo) as data:
        before = len(data["claims"])
        data["claims"] = [c for c in data["claims"]
                          if not (c["session"] == session and (files is None or c["file"].rstrip("/") in files))]
        return before - len(data["claims"])


def release_stage(repo: Path, stage: str) -> int:
    """A stage closed: the claims taken for its tasks are let go. A file held only by editing it stays held."""
    if not store_path(repo).exists():
        return 0
    with locked(repo) as data:
        before = len(data["claims"])
        data["claims"] = [c for c in data["claims"] if c["task"] == EDIT_LEASE or c.get("stage") != stage]
        return before - len(data["claims"])


def holders(repo: Path, file: str, session: str = "") -> list[dict]:
    """Live claims on a file by other chats."""
    data = load(repo)
    file = normalize_path(file)
    now = _now()
    return [dict(c, who=label(data, c["session"])) for c in data["claims"]
            if covers(c["file"], file) and c["session"] != session and alive(data, c["session"], now)]


def live_claims(repo: Path, exclude: str = "") -> list[dict]:
    """Every live claim by other chats, as {file, task, who}: holders() for all files, the board as a query parameter."""
    data = load(repo)
    now = _now()
    return [{"file": c["file"], "task": c["task"], "who": label(data, c["session"])} for c in data["claims"]
            if c["session"] != exclude and alive(data, c["session"], now)]


def mine(repo: Path, session: str) -> list[dict]:
    """This chat's claims, oldest first."""
    return [c for c in load(repo)["claims"] if c["session"] == session]


def outside_routes(repo: Path, session: str, file: str) -> list[str]:
    """The tasks this chat took when `file` is not among the files it holds; empty when it took none."""
    held = mine(repo, session)
    tasks = list(dict.fromkeys(c["task"] for c in held if c["task"] != EDIT_LEASE))
    file = normalize_path(file)
    if not tasks or any(covers(c["file"], file) for c in held):
        return []
    # ticking or revising its own task is part of the task: the tasks.md of a spec it took is in scope
    specs = {t.rsplit("/", 1)[0] for t in tasks if "/" in t}
    if file.endswith("/tasks.md") and file.rsplit("/", 2)[-2] in specs:
        return []
    return tasks


def shown(repo: Path, session: str, file: str) -> bool:
    """This chat was already shown what is in force on `file` (a pitfall does not change within a chat)."""
    s = load(repo)["sessions"].get(session) or {}
    return normalize_path(file) in s.get("shown", [])


def mark_shown(repo: Path, session: str, file: str) -> None:
    with locked(repo) as data:
        s = data["sessions"].setdefault(session, {"started": _now(), "machine": machine_name()})
        files = s.setdefault("shown", [])
        if normalize_path(file) not in files:
            files.append(normalize_path(file))


# ---------------------------------------------------------------------------- lost work
def _file_key(root: Path, file: str) -> str:
    """The file in its own checkout: the same path in another worktree is another file, nothing is lost there."""
    return f"{root.resolve().as_posix()}|{normalize_path(file)}"


def saw(root: Path, session: str, files: list[str]) -> None:
    """This chat has just read these files."""
    with locked(root) as data:
        s = data["sessions"].setdefault(session, {"started": _now(), "machine": machine_name(), "seen": _now()})
        s.setdefault("read", {}).update({_file_key(root, f): _now() for f in files})


def wrote(root: Path, session: str, files: list[str]) -> None:
    """This chat has just written these files, so it also knows what is in them."""
    with locked(root) as data:
        now = _now()
        writes = data.setdefault("writes", {})
        for k in [k for k, w in writes.items() if now - w["at"] > WRITES_KEPT]:
            del writes[k]
        s = data["sessions"].setdefault(session, {"started": now, "machine": machine_name(), "seen": now})
        for f in files:
            writes[_file_key(root, f)] = {"session": session, "at": now}
            s.setdefault("read", {})[_file_key(root, f)] = now


def changed_since_read(root: Path, session: str, file: str) -> dict | None:
    """{who, at} when another chat wrote the file after this chat last read or wrote it, also if that chat has ended.
    By the edits the hooks saw, not by the file's contents: a formatter that runs after an edit is not another chat."""
    data = load(root)
    key = _file_key(root, file)
    last = data.get("writes", {}).get(key)
    read = (data["sessions"].get(session) or {}).get("read", {}).get(key)
    if not last or read is None or last["session"] == session or last["at"] <= read:
        return None
    return {"who": label(data, last["session"]), "at": last["at"]}


def lost_work_message(file: str, change: dict) -> str:
    return (f"{change['who']} changed {file} ({ago(change['at'])}) after this chat last read it. This edit was stopped "
            "once so that work is not lost: read the file again, keep that change, and then make your edit.")


def record_verify(repo: Path, session: str, ok: bool) -> None:
    with locked(repo) as data:
        s = data["sessions"].setdefault(session, {"started": _now(), "machine": machine_name()})
        s["verified"] = {"at": _now(), "ok": ok}


def first_warning(repo: Path, session: str, file: str) -> bool:
    """True the first time this chat meets a held file (it is stopped and told);
    False when it was already warned in the last ACK_WINDOW (the edit goes through)."""
    key = f"{session}|{normalize_path(file)}"
    with locked(repo) as data:
        acks = data.setdefault("acks", {})
        now = _now()
        for k in [k for k, t in acks.items() if now - t > ACK_WINDOW]:
            del acks[k]
        if key in acks:
            return False
        acks[key] = now
        return True


@dataclass
class Board:
    sessions: list[dict]
    claims: list[dict]


def board(repo: Path) -> Board:
    data = load(repo)
    now = _now()
    sessions = []
    for sid, s in data["sessions"].items():
        if alive(data, sid, now):
            sessions.append({"session": sid, "who": label(data, sid), "cwd": s.get("cwd", ""),
                             "since": s.get("started", now), "seen": s.get("seen", now),
                             "verified": s.get("verified"), "coupled": s.get("coupled") or {}})
    claims = [dict(c, who=label(data, c["session"])) for c in data["claims"] if alive(data, c["session"], now)]
    return Board(sorted(sessions, key=lambda s: s["since"]), sorted(claims, key=lambda c: (c["session"], c["file"])))


def ago(t: float) -> str:
    m = int((_now() - t) // 60)
    return "just now" if m < 1 else f"{m} min ago" if m < 120 else f"{m // 60} h ago"


def format_board(b: Board, me: str = "") -> str:
    if not b.sessions:
        return "No other chat is working in this repository on this machine."
    out = [f"{len(b.sessions)} active chat{'' if len(b.sessions) == 1 else 's'} in this repository:"]
    now = _now()
    for s in b.sessions:
        you = " (you)" if s["session"] == me else ""
        held = [c for c in b.claims if c["session"] == s["session"]]
        quiet = now - s["seen"]
        note = (f" — quiet for {int(quiet // 60)} min and still holds its files"
                if held and quiet >= QUIET_AFTER else "")
        out.append(f"\n- {s['who']}{you}, started {ago(s['since'])}, last seen {ago(s['seen'])}{note}")
        tasks: dict[str, list[str]] = {}
        titles: dict[str, str] = {}
        for c in held:
            tasks.setdefault(c["task"], []).append(c["file"])
            titles[c["task"]] = titles.get(c["task"]) or c.get("title", "")
        for task, files in tasks.items():
            name = f"{task} — {titles[task]}" if titles[task] else task
            out.append(f"  {name}: {', '.join(files[:6])}" + (f" (+{len(files) - 6})" if len(files) > 6 else ""))
        if not held:
            out.append("  holds no files")
        for task, pairs in s.get("coupled", {}).items():
            if task not in tasks:
                continue                                    # a task it no longer holds
            for f, n in pairs:
                for c in b.claims:
                    if c["file"] == f and c["session"] != s["session"]:
                        out.append(f"  {task} changes with {f} ({n} commits together), held by {c['who']}")
        if s.get("verified"):
            v = s["verified"]
            out.append(f"  last verify: {'passed' if v['ok'] else 'FAILED'} {ago(v['at'])}")
    return "\n".join(out)


def warning(conflicts: list[dict]) -> str:
    c = max(conflicts, key=lambda c: c["at"])
    task = "editing it" if c["task"] == EDIT_LEASE else f"task: {c['task']}"
    return (f"{c['file']} is held by {c['who']} since {ago(c['since'])} ({task}). "
            "Editing it here may overwrite that chat's work. One git worktree per chat avoids this.")


def in_force_message(file: str, entries: list) -> str:
    """The pitfalls and decisions in force on a file, as the reason an edit was stopped once."""
    lines = [f"before editing {file}, read what is in force on it:"]
    for e in entries:
        state = "" if e.status == "confirmed" else ", proposed"
        title = " ".join(e.title.split())
        lines.append(f"- [{e.type}{state}] {title if len(title) <= 240 else title[:239].rsplit(' ', 1)[0] + ' …'}")
    lines.append("This edit was stopped once so you can take it into account. Make the edit again to continue.")
    return "\n".join(lines)


def outside_message(file: str, tasks: list[str]) -> str:
    return (f"{file} is not in the routes of {', '.join(tasks)}, the task this chat took. This edit was stopped "
            "once so you can check: tell the person and ask whether it belongs to the task. If they agree, make the "
            f"same edit again within {ACK_WINDOW // 60} minutes and it will go through; otherwise leave the file.")


def stop_message(conflicts: list[dict]) -> str:
    return (warning(conflicts) + " This edit was stopped once so you can check: tell the person and ask "
            f"whether to go ahead. If they agree, make the same edit again within {ACK_WINDOW // 60} minutes "
            "and it will go through; otherwise pick another file.")
