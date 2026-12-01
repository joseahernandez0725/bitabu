"""`since_last_sync`: what changed since the last chat on this machine looked.

A short summary instead of re-reading long files: commits, log entries added
(decisions, pitfalls, spec changes, stages), what waits for approval, the open stage,
and whether the graph is behind. Fast on purpose (git and the log only, no graph
query), because it runs in the session-start hook.

The last commit seen is kept per machine in `<git-common-dir>/bitabu/last_sync.json`
(never committed): each machine has its own "since".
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


def mark(repo: Path) -> str:
    head = _git(repo, "rev-parse", "HEAD").strip()
    path = marker_path(repo)
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        data = {}
    data[writer.machine_name()] = {"sha": head, "at": time.time()}
    path.write_text(json.dumps(data, indent=1), encoding="utf-8")
    return head


def graph_behind(repo: Path, graph: Path) -> str:
    """'' when the graph is current; otherwise why it is not."""
    if not graph.exists():
        return "no graph yet: run `bitabu build`"
    head_time = int(_git(repo, "log", "-1", "--format=%ct").strip() or 0)
    built = graph.stat().st_mtime
    return "the graph is older than the last commit: run `bitabu build`" if head_time > built else ""


def summary(repo: Path, graph: Path | None = None, max_commits: int = 6) -> str:
    repo = repo.resolve()
    since = last_seen(repo)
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
    out.append(f"- open stage: {stage or 'none'}")
    if pending:
        out.append(f"- waiting for the person's approval: {len(pending)} ({', '.join(e.id for e in pending[:3])}"
                   + (", …" if len(pending) > 3 else "") + ")")
    if graph is not None:
        behind = graph_behind(repo, graph)
        if behind:
            out.append(f"- {behind}")
    return "\n".join(out)
