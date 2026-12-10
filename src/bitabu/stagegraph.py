"""Stages and teams as relations in the graph, written by `bitabu build` so the view and any question about a
stage or a team read them with Cypher.

A stage is the entry that opened it (an `:Entry:Stage` with `opens_stage = true`; early logs recorded some stages
closed in one entry, which then opens them too). `bitabu build` writes, with the definitions the log records:

- `(:Entry)-[:ADDED_IN]->(:Commit)`: the commit that added an entry's file (none while it is not committed);
- `(:Entry:Stage)-[:ON_MACHINE]->(:Machine)`: the machine in a stage entry's id;
- `(:Entry)-[:PART_OF]->(stage)`: every entry recorded under that stage;
- `(:Commit)-[:IN_STAGE {order}]->(stage)`: from the commit that opened it to the one that closed it (or HEAD), in
  git's order; the opening commit counts only if it does not also close another stage;
- `(:Commit)-[:LEFT_STALE]->(:Task)`: a later commit that changed a done task's files with no review of the task;
- `(:Task)-[:IN_STAGE {effect}]->(stage)`: tasks whose own lines a commit of the stage changed (`revisited`), and
  tasks a commit of the stage left stale (`stale`). A task can be in several stages.

Only `bitabu build` writes them: hooks never open the graph, since Relate allows one writer at a time.
"""
from __future__ import annotations

import re
import subprocess
from pathlib import Path

from . import queries, worklog


def _git(repo: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True,
                          encoding="utf-8", errors="replace").stdout


def added_in(repo: Path) -> dict[str, str]:
    """For each log file, the commit that added it, from one `git log` (a file not committed yet is missing)."""
    out = _git(repo, "log", "--diff-filter=A", "--no-renames", "--name-only", "--format=%x00%H", "--", ".worklog")
    added: dict[str, str] = {}
    for block in out.split("\x00")[1:]:               # newest first, so the oldest commit is written last
        sha, *paths = block.split("\n")
        for path in paths:
            if path.strip():
                added[path.strip()] = sha.strip()
    return added


def machine_of(entry_id: str, stage: str) -> str:
    """The machine in a stage entry's id: between the date and the topic, which starts with the stage name.

    An id alone is ambiguous (in "2026-11-02-demo-laptop-x" the machine could be "demo"), but a stage entry's topic
    always starts with "stage-<nn>", so it can be split there."""
    m = re.match(r"^\d{4}-\d{2}-\d{2}-(.+?)-" + re.escape(stage.lower().replace("_", "-")) + r"(?:-|$)", entry_id)
    return m.group(1) if m else "?"


def stages(repo: Path, wl: worklog.Worklog) -> list[dict]:
    """Each stage with its opening and closing entries and its commits, in git's order."""
    order = _git(repo, "log", "--reverse", "--no-merges", "--format=%H").split()
    by_stage: dict[str, list[worklog.Entry]] = {}
    for e in wl.entries.values():
        if e.type == "stage":
            by_stage.setdefault(e.stage, []).append(e)
    added_by_path = added_in(repo)
    added = {e.id: added_by_path.get(e.path, "") for es in by_stage.values() for e in es}
    out = []
    for stage, entries in sorted(by_stage.items()):
        closing = min((e for e in entries if e.status == "closed"), key=lambda e: e.id, default=None)
        opening = min((e for e in entries if e.status == "open"), key=lambda e: e.id, default=closing)
        if opening is None:
            continue
        open_sha = added[opening.id]
        close_sha = added[closing.id] if closing else ""
        shas: list[str] = []
        if open_sha in order:
            start = order.index(open_sha)
            if any(e.status == "closed" and e.stage != stage and added[e.id] == open_sha
                   for es in by_stage.values() for e in es):
                start += 1
            end = order.index(close_sha) + 1 if close_sha in order else len(order)
            shas = order[start:end]
        out.append({"stage": stage, "opening": opening, "closing": closing, "commits": shas})
    return out


def index_stages(db, repo: Path, wl: worklog.Worklog) -> dict:
    """Write the stage relations; call it after the history, the specs and the log are in the graph."""
    repo = repo.resolve()
    rows = stages(repo, wl)
    db.write("CREATE INDEX machine_name IF NOT EXISTS FOR (m:Machine) ON (m.name)")
    added = added_in(repo)
    db.write_rows("UNWIND $rows AS row MATCH (e:Entry {id: row.id}) MATCH (c:Commit {sha: row.sha}) "
                  "MERGE (e)-[:ADDED_IN]->(c)",
                  [{"id": e.id, "sha": added[e.path]} for e in wl.entries.values() if e.path in added])
    db.write_rows("UNWIND $rows AS row MATCH (e:Entry {id: row.id}) MERGE (m:Machine {name: row.machine}) "
                  "MERGE (e)-[:ON_MACHINE]->(m)",
                  [{"id": e.id, "machine": machine_of(e.id, e.stage)} for e in wl.entries.values() if e.type == "stage"])
    db.write_rows("UNWIND $rows AS row MATCH (o:Entry {id: row.id}) SET o.opens_stage = true",
                  [{"id": r["opening"].id} for r in rows])
    opening_of = {r["stage"]: r["opening"].id for r in rows}
    db.write_rows("UNWIND $rows AS row MATCH (e:Entry {id: row.id}) MATCH (o:Entry {id: row.stage}) "
                  "MERGE (e)-[:PART_OF]->(o)",
                  [{"id": e.id, "stage": opening_of[e.stage]} for e in wl.entries.values()
                   if e.stage in opening_of and e.id != opening_of[e.stage]])
    in_stage = db.write_rows("UNWIND $rows AS row MATCH (c:Commit {sha: row.sha}) MATCH (o:Entry {id: row.stage}) "
                             "MERGE (c)-[r:IN_STAGE]->(o) SET r.order = row.order",
                             [{"sha": sha, "stage": r["opening"].id, "order": i}
                              for r in rows for i, sha in enumerate(r["commits"])])
    left_stale = [{"sha": c["sha"], "task": t["task"]} for t in queries.stale_tasks(db)
                  for f in t["files"] for c in f["changes"]]
    db.write_rows("UNWIND $rows AS row MATCH (c:Commit {sha: row.sha}) MATCH (t:Task {key: row.task}) "
                  "MERGE (c)-[:LEFT_STALE]->(t)", left_stale)
    for effect, rel in (("revisited", "REVISITED"), ("stale", "LEFT_STALE")):
        db.write(f"MATCH (t:Task)<-[:{rel}]-(:Commit)-[:IN_STAGE]->(o:Entry) "
                 f"WITH DISTINCT t, o MERGE (t)-[:IN_STAGE {{effect: '{effect}'}}]->(o)")
    return {"stages": len(rows), "commits_in_stages": in_stage, "left_stale": len(left_stale)}
