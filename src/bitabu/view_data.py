"""The data behind `bitabu graph`: everything the view shows comes from here, nothing is made up by the view.

Definitions (each one recorded as a decision in the log):
- team: git author + machine ("Ana @ laptop-2"); a stage's machine comes from the id of the entry that opened it,
  its author from the commit that added that entry; chats on this machine come from the session board.
- stage owner: the team that opened it.
- tasks of a stage: tasks whose own lines in tasks.md a commit of the stage changed (REVISITED: created, ticked or
  revised while the stage was open), and tasks a commit of the stage left stale. A task can belong to several stages.
- commits of a stage: from the commit that opened it to the one that closed it (or HEAD); the opening commit counts
  only if it does not also close another stage.
- last activity of a team: the latest of its chats' last hook (session board) and its commits, in UTC.
"""
from __future__ import annotations

import datetime as _dt
import re
import subprocess
from pathlib import Path

from . import coord, queries, worklog, writer
from .relate_client import Relate

ACTIVE_FOR = 5 * 60   # seconds: a team that acted in the last 5 minutes is "active"


def _git(repo: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True,
                          encoding="utf-8", errors="replace").stdout


def _iso(ts: float) -> str:
    return _dt.datetime.fromtimestamp(ts, _dt.timezone.utc).isoformat(timespec="seconds")


def _added_in(repo: Path, rel: str) -> tuple[str, str, float]:
    """(sha, author name, unix time) of the commit that added a file; empty when not committed yet."""
    out = _git(repo, "log", "--diff-filter=A", "--format=%H%x1f%aN%x1f%at", "--", rel).strip().splitlines()
    if not out:
        return "", "", 0.0
    sha, name, at = out[-1].split("\x1f")
    return sha, name, float(at)


def _machine(entry_id: str, stage: str) -> str:
    """The machine in a stage entry's id: between the date and the topic, which starts with the stage name.

    An id alone is ambiguous (in "2026-11-02-demo-laptop-x" the machine could be "demo"), but a stage entry's topic
    always starts with "stage-<nn>", so it can be split there."""
    m = re.match(r"^\d{4}-\d{2}-\d{2}-(.+?)-" + re.escape(stage.lower().replace("_", "-")) + r"(?:-|$)", entry_id)
    return m.group(1) if m else "?"


def collect(repo: Path, graph: Path, now: float | None = None) -> dict:
    repo = repo.resolve()
    prefix = repo.name
    rel = lambda p: p.split("/", 1)[1] if p.startswith(prefix + "/") else p  # noqa: E731
    now = now if now is not None else _dt.datetime.now(_dt.timezone.utc).timestamp()
    wl = worklog.load(repo)
    me = _git(repo, "config", "user.name").strip() or "me"

    with Relate(graph, read_only=True) as db:
        tasks = db.read("MATCH (s:Spec)-[:HAS_TASK]->(t:Task) WHERE NOT EXISTS { MATCH (t)<-[:SUBTASK_OF]-(:Task) } "
                        "RETURN t.key AS key, t.title AS title, t.done AS done ORDER BY key")
        stale = {r["task"]: r for r in queries.stale_tasks(db)}
        revisits = db.read("MATCH (c:Commit)-[:REVISITED]->(t:Task) RETURN c.sha AS sha, t.key AS task")
        impl = db.read("MATCH (t:Task)-[r:IMPLEMENTED_IN]->(f:File) WHERE r.via_mention RETURN t.key AS task, f.path AS file")
        affects = db.read("MATCH (e:Entry)-[:AFFECTS]->(f:File) WHERE e.current AND e.type IN ['decision', 'pitfall'] "
                          "RETURN e.id AS id, e.type AS type, e.title AS title, f.path AS file")
        stale_docs = {r["doc"]: r for r in queries.stale_docs(db)}
        commits = db.read("MATCH (c:Commit) OPTIONAL MATCH (p:Person)-[:AUTHORED]->(c) "
                          "RETURN c.sha AS sha, c.subject AS subject, toString(c.authored_at) AS date, p.name AS author")

    files_of: dict[str, list[str]] = {}
    for r in impl:
        files_of.setdefault(r["task"], []).append(rel(r["file"]))
    revisited_by: dict[str, set[str]] = {}
    for r in revisits:
        revisited_by.setdefault(r["sha"], set()).add(r["task"])
    commit_info = {c["sha"]: c for c in commits}
    order = _git(repo, "log", "--reverse", "--no-merges", "--format=%H").split()

    # ------------------------------------------------------------------ board and teams
    board = coord.load(repo)
    teams: dict[str, dict] = {}

    def team(name: str, machine: str) -> dict:
        key = f"{name} @ {machine}"
        return teams.setdefault(key, {"key": key, "name": name, "machine": machine, "last": 0.0, "chats": 0})

    for sid, s in board["sessions"].items():
        if coord.alive(board, sid, now):
            t = team(me, s.get("machine") or writer.machine_name())
            t["chats"] += 1
            t["last"] = max(t["last"], s.get("seen", 0.0))

    # ------------------------------------------------------------------ stages
    stage_rows = []
    by_stage: dict[str, list[worklog.Entry]] = {}
    for e in wl.entries.values():
        if e.type == "stage":
            by_stage.setdefault(e.stage, []).append(e)
    closed_stages = wl.closed_stages()
    for stage, entries in sorted(by_stage.items()):
        closing = min((e for e in entries if e.status == "closed"), key=lambda e: e.id, default=None)
        # early stages of a log may have been recorded closed in one entry: that entry opens them too
        opening = min((e for e in entries if e.status == "open"), key=lambda e: e.id, default=closing)
        if opening is None:
            continue
        open_sha, author, open_at = _added_in(repo, opening.path)
        owner = team(author or me, _machine(opening.id, stage))
        owner["last"] = max(owner["last"], open_at)
        close_sha = _added_in(repo, closing.path)[0] if closing else ""
        if open_sha in order:
            start = order.index(open_sha)
            closes_other = any(e.status == "closed" and e.stage != stage and _added_in(repo, e.path)[0] == open_sha
                               for es in by_stage.values() for e in es)
            if closes_other:
                start += 1
            end = order.index(close_sha) + 1 if close_sha in order else len(order)
            shas = order[start:end]
        else:
            shas = []
        stage_commits, stage_tasks, other_authors = [], set(), set()
        for sha in shas:
            info = commit_info.get(sha, {})
            effects = [{"task": t, "effect": "revisited"} for t in sorted(revisited_by.get(sha, ()))]
            stage_tasks |= revisited_by.get(sha, set())
            left_stale = [t for t, r in sorted(stale.items())
                          if any(c["sha"] == sha for f in r["files"] for c in f["changes"])]
            effects += [{"task": t, "effect": "stale"} for t in left_stale]
            stage_tasks |= set(left_stale)   # a task this stage left stale belongs to it too
            if info.get("author"):
                same = info["author"] == owner["name"]
                t = team(info["author"], owner["machine"] if same else "?")  # git does not record machines
                t["last"] = max(t["last"], _parse(info.get("date", "")))
                if not same:
                    other_authors.add(t["key"])
            stage_commits.append({"sha": sha[:7], "subject": info.get("subject", ""), "date": info.get("date", ""),
                                  "effects": effects})
        stage_rows.append({"name": stage, "title": opening.body.split(":", 1)[-1].strip(),
                           "status": "closed" if stage in closed_stages else "open",
                           "owner": owner["key"], "others": sorted(other_authors), "tasks": sorted(stage_tasks),
                           "commits": stage_commits})

    # ------------------------------------------------------------------ tasks
    claims = {c["file"]: c for c in board["claims"] if coord.alive(board, c["session"], now)}
    task_rows = []
    for t in tasks:
        key = t["key"]
        files = sorted(set(files_of.get(key, [])))
        status = "stale" if key in stale else ("closed" if t["done"] else "open")
        since = ""
        if key in stale:
            changes = [c for f in stale[key]["files"] for c in f["changes"]]
            since = min(changes, key=lambda c: c["date"])["sha"][:7] if changes else ""
        entries = [{"type": a["type"], "title": a["title"], "id": a["id"]} for a in affects
                   if rel(a["file"]) in files]
        docs = [rel(d) for d, r in stale_docs.items() if any(rel(f["file"]) in files for f in r["files"])]
        holder = next((claims[f] for f in files if f in claims), None)
        holder_session = board["sessions"].get(holder["session"], {}) if holder else {}
        task_rows.append({"key": key, "title": t["title"], "status": status, "stale_since": since, "files": files,
                          "entries": _unique(entries), "stale_docs": sorted(set(docs)),
                          "claimed_by": coord.label(board, holder["session"]) if holder else "",
                          "claim_task": holder["task"] if holder else "",
                          # the team holding it and when that chat last acted (UTC): the view pulses if < 5 min
                          "claim_team": f"{me} @ {holder_session.get('machine', '?')}" if holder else "",
                          "claim_last": _iso(holder_session.get("seen", 0.0)) if holder_session.get("seen") else ""})

    # ------------------------------------------------------------------ log
    current = [e for e in wl.entries.values() if wl.current(e.id) and e.type in ("decision", "pitfall", "handover")]
    log = {kind: [{"id": e.id, "title": e.title, "status": e.status, "date": e.date}
                  for e in sorted(current, key=lambda e: e.id, reverse=True) if e.type == kind]
           for kind in ("decision", "pitfall", "handover")}

    team_rows = []
    for t in teams.values():
        if t["key"].endswith(" @ ?") and any(o["name"] == t["name"] and not o["key"].endswith(" @ ?")
                                              for o in teams.values()):
            continue  # an author already known with a machine
        team_rows.append({**t, "last": _iso(t["last"]) if t["last"] else "",
                          "active": bool(t["last"]) and now - t["last"] < ACTIVE_FOR})
    return {"project": prefix, "generated_at": _iso(now), "teams": sorted(team_rows, key=lambda t: t["key"]),
            "stages": stage_rows, "tasks": task_rows, "log": log}


def _parse(date: str) -> float:
    try:
        return _dt.datetime.fromisoformat(re.sub(r"Z$", "+00:00", date)).timestamp()
    except ValueError:
        return 0.0


def _unique(rows: list[dict]) -> list[dict]:
    seen, out = set(), []
    for r in rows:
        if r["id"] not in seen:
            seen.add(r["id"])
            out.append(r)
    return out
