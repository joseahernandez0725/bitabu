"""`since_last_sync`: what changed since the last chat on this machine looked.

A short summary instead of re-reading long files: commits, log entries added
(decisions, pitfalls, spec changes, stages), what waits for approval, the open stage,
and whether the graph is behind. Fast on purpose (git and the log only, no graph
query), because it runs in the session-start hook.

The last commit seen is kept per machine in `<git-common-dir>/bitabu/last_sync.json`
(never committed): each machine has its own "since". Each chat's start also keeps the mark it summarised
from, so the MCP tool, asked again with that chat's session id, repeats the start summary with whatever
arrived since, instead of "no new commits" because the start already moved the mark.
"""
from __future__ import annotations

import json
import subprocess
import time
from pathlib import Path

from . import coord, worklog, writer


def _git(repo: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True,
                          encoding="utf-8", errors="replace").stdout


def marker_path(repo: Path) -> Path:
    return coord.store_path(repo).with_name("last_sync.json")


def last_seen(repo: Path) -> str:
    try:
        return json.loads(marker_path(repo).read_text(encoding="utf-8")).get(writer.machine_name(), {}).get("sha", "")
    except (FileNotFoundError, json.JSONDecodeError):
        return ""


CHAT_DAYS = 1          # a chat's "since" is kept for a day


def mark(repo: Path, session: str = "") -> str:
    """Move this machine's mark to HEAD. With a session id (a chat's start), first keep the mark it summarised
    from as that chat's "since"."""
    head = _git(repo, "rev-parse", "HEAD").strip()
    now = time.time()
    with coord.locked(repo, path=marker_path(repo)) as data:   # two chats may start at once
        mine = data.setdefault(writer.machine_name(), {})
        chats = {k: v for k, v in (mine.get("chats") or {}).items() if now - v.get("at", 0) < CHAT_DAYS * 86400}
        if session:
            chats[session] = {"since": mine.get("sha", ""), "at": now}
        mine.update({"sha": head, "at": now, "chats": chats})
    return head


def chat_since(repo: Path, session: str) -> str | None:
    """The mark a chat's start summarised from ("" when it was the first chat here); None for an unknown chat."""
    try:
        mine = json.loads(marker_path(repo).read_text(encoding="utf-8")).get(writer.machine_name(), {})
    except (FileNotFoundError, json.JSONDecodeError):
        return None
    chat = (mine.get("chats") or {}).get(session)
    return chat.get("since", "") if chat else None


def graph_behind(repo: Path, graph: Path) -> str:
    """'' when the graph is current; otherwise why it is not."""
    if not graph.exists():
        return "no graph yet: run `bitabu build`"
    head_time = int(_git(repo, "log", "-1", "--format=%ct").strip() or 0)
    built = graph.stat().st_mtime
    return "the graph is older than the last commit: run `bitabu build`" if head_time > built else ""


def summary(repo: Path, graph: Path | None = None, max_commits: int = 6, since: str | None = None) -> str:
    """What changed since this machine's mark, or since `since` (a chat's start mark; "" is the first time here)."""
    repo = repo.resolve()
    since = last_seen(repo) if since is None else since
    if since and not _git(repo, "cat-file", "-t", since).strip():
        since = ""  # history was rewritten; fall back to recent work
    rng = f"{since}..HEAD" if since else "-10"   # first time here: the last 10 commits
    log = _git(repo, "log", "--no-merges", "--format=%h%x1f%s", rng)
    commits = [l.split("\x1f", 1) for l in log.splitlines() if "\x1f" in l]
    head = _git(repo, "rev-parse", "--short", "HEAD").strip()

    wl = worklog.load(repo)
    added_paths = set(_git(repo, "log", "--diff-filter=A", "--name-only", "--format=", rng,
                           "--", worklog.WORKLOG_DIR).split())
    added_paths |= set(_git(repo, "ls-files", "--others", "--exclude-standard", "--", worklog.WORKLOG_DIR).split())
    new = [e for e in wl.entries.values() if e.path in added_paths]
    pending = sorted((e for e in wl.entries.values() if e.status == "proposed" and wl.current(e.id)),
                     key=lambda e: e.id)
    stage = writer.open_stage(wl)

    out = [("Since the last chat on this machine" if since else "No earlier chat on this machine; recent work")
           + f" (now at {head}):"]
    if not commits:
        out.append("- no new commits")
    else:
        out.append(f"- {len(commits)} commits" + ("" if since else " (latest)") + ":")
        out += [f"  {sha} {subject[:90]}" for sha, subject in commits[:max_commits]]
        if len(commits) > max_commits:
            out.append(f"  … {len(commits) - max_commits} more")
    for type_, title in (("decision", "decisions"), ("pitfall", "pitfalls"), ("change", "spec changes"),
                         ("handover", "hand-overs")):
        rows = [e for e in new if e.type == type_ and wl.current(e.id)]
        if rows:
            out.append(f"- new {title}:")
            out += [f"  {e.title[:110]} [{e.status}]" for e in rows[:5]]
    closed = [e for e in new if e.type == "stage" and e.status == "closed"]
    if closed:
        out.append(f"- stages closed: {', '.join(sorted(e.stage for e in closed))}")
    others = [f"{e.stage} (on {e.machine or 'another machine'})" for e in writer.open_stages(wl) if e.stage != stage]
    out.append(f"- open stage: {stage or 'none'}" + (f"; also open: {', '.join(others)}" if others else ""))
    if pending:
        out.append(f"- waiting for the person's approval: {len(pending)} ({', '.join(e.id for e in pending[:3])}"
                   + (", …" if len(pending) > 3 else "") + ")")
    if graph is not None:
        behind = graph_behind(repo, graph)
        if behind:
            out.append(f"- {behind}")
    return "\n".join(out)
