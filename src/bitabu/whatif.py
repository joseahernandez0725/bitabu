"""`bitabu whatif`: what a commit would leave stale, before it is made.

The usual questions are asked twice on a throwaway copy of the graph: as it is, and with one more commit in it that
touches the files changed in the checkout. The answer is the difference. The graph itself is never written.
"""
from __future__ import annotations

import datetime as _dt
import shutil
import tempfile
from pathlib import Path

from . import queries, specs
from .relate_client import Relate

SHA = "WORKING"

ADD_COMMIT = """
CREATE (c:Commit {sha: $sha, subject: 'changes not committed yet', authored_at: datetime($at), files_changed: size($paths)})
WITH c UNWIND $paths AS path MATCH (f:File {path: path}) MERGE (c)-[:TOUCHED]->(f)
"""
EDITED_DOCS = """
MATCH (d:Doc)-[r:LAST_CHANGED_IN]->(:Commit) WHERE d.path IN $paths
MATCH (c:Commit {sha: $sha}) DELETE r MERGE (d)-[:LAST_CHANGED_IN]->(c)
"""
REVISITED = """
UNWIND $tasks AS key MATCH (t:Task {key: key}) MATCH (c:Commit {sha: $sha}) MERGE (c)-[:REVISITED]->(t)
"""


def working_files(repo: Path) -> list[str]:
    """Files changed since HEAD, staged or not, and new files. A file only moved, with the same lines, is not one."""
    parts = specs.git(repo, "diff", "HEAD", "-M", "--relative", "--name-status", "-z").split("\0")
    files: list[str] = []
    i = 0
    while i < len(parts) and parts[i]:
        if parts[i][0] in "RC":
            if parts[i][0] == "R" and parts[i] != "R100":
                files.append(parts[i + 1])               # the graph knows it by its name at HEAD
            files.append(parts[i + 2])
            i += 3
        else:
            files.append(parts[i + 1])
            i += 2
    files += [f for f in specs.git(repo, "ls-files", "--others", "--exclude-standard", "-z").split("\0") if f]
    return sorted({f for f in files if not f.startswith(".bitabu/")})    # the graph itself, where git does not ignore it


def revisited_tasks(repo: Path, files: list[str]) -> list[str]:
    """Tasks whose own lines in tasks.md changed since HEAD."""
    out: set[str] = set()
    for path in files:
        if not path.endswith("/tasks.md") or not (repo / path).is_file():
            continue
        spec = path.rsplit("/", 2)[-2]
        old = specs.task_spans(specs.git(repo, "show", f"HEAD:./{path}"))
        new = specs.task_spans((repo / path).read_text(encoding="utf-8", errors="replace"))
        for line in specs.git(repo, "diff", "HEAD", "-U0", "--no-color", "--", path).splitlines():
            h = specs.HUNK.match(line)
            if h:
                a, b, c, d = (int(x) if x is not None else 1 for x in h.groups())
                out |= {f"{spec}/{n}" for n in specs._tasks_in(old, a, b) | specs._tasks_in(new, c, d)}
    return sorted(out)


def _by_file(rows: list[dict], key: str) -> dict[str, list[str]]:
    """{task or doc: the files of this change that make it stale}."""
    return {r[key]: [f["file"] for f in r["files"] if any(c["sha"] == SHA for c in f["changes"])] for r in rows}


def whatif(repo: Path, graph: Path, files: list[str] | None = None) -> dict:
    """`files`: ask about editing these instead of what the checkout has changed."""
    repo = repo.resolve()
    changed = sorted({f.replace("\\", "/").removeprefix("./") for f in files}) if files else working_files(repo)
    revisited = [] if files else revisited_tasks(repo, changed)
    paths = [queries.stored(repo.name, f) for f in changed]
    with tempfile.TemporaryDirectory(prefix="bitabu-whatif-") as tmp:
        copy = Path(tmp) / "graph"
        shutil.copytree(graph, copy)
        with Relate(copy) as db:
            head = specs.git(repo, "rev-list", "--no-merges", "-1", "HEAD").strip()
            behind = bool(head) and not db.read(queries.HAS_COMMITS, shas=[head])
            known = {r["p"] for r in db.read("MATCH (f:File) WHERE f.path IN $paths RETURN f.path AS p", paths=paths)}
            tasks, docs = queries.stale_tasks(db), queries.stale_docs(db)
            db.write(ADD_COMMIT, sha=SHA, at=_after_all(db), paths=paths)
            db.write(EDITED_DOCS, sha=SHA, paths=paths)
            db.write(REVISITED, sha=SHA, tasks=revisited)
            tasks_then, docs_then = queries.stale_tasks(db), queries.stale_docs(db)
    titles = {r["task"]: r["title"] for r in tasks + tasks_then}
    was, then = {r["task"] for r in tasks}, _by_file(tasks_then, "task")
    docs_was, docs_now = {r["doc"] for r in docs}, _by_file(docs_then, "doc")
    short = lambda fs: [queries.rel(f) for f in fs]  # noqa: E731
    return {
        "files": changed, "asked": bool(files), "graph_behind": behind,
        "unknown": [f for f, p in zip(changed, paths) if p not in known],
        "tasks": [{"task": t, "title": titles[t], "files": short(then[t])}
                  for t in sorted(then, key=queries._natural) if t not in was],
        "docs": [{"doc": queries.rel(d), "files": short(docs_now[d])} for d in sorted(docs_now) if d not in docs_was],
        "already": sorted((t for t in then if t in was and then[t]), key=queries._natural),
        "settled": sorted(was - set(then), key=queries._natural) + sorted(short(docs_was - set(docs_now))),
    }


def _after_all(db: Relate) -> str:
    """Now, or just after the newest commit when that one is dated in the future."""
    now = _dt.datetime.now(_dt.timezone.utc)
    last = db.read("MATCH (c:Commit) RETURN toString(max(c.authored_at)) AS last")[0]["last"]
    if last:
        now = max(now, _dt.datetime.fromisoformat(last.replace("Z", "+00:00")) + _dt.timedelta(seconds=1))
    return now.isoformat()


def format_whatif(r: dict) -> str:
    what = "editing these files" if r["asked"] else "committing what is changed here"
    if not r["files"]:
        return "Nothing is changed since the last commit. To ask about files before editing them: bitabu whatif <files>."
    out = [f"What {what} would leave stale ({queries._n(len(r['files']), 'file')}). {queries.NOTE}"]
    if r["graph_behind"]:
        out.append("The graph is older than the last commit: run `bitabu build` first for a complete answer.")
    if r["tasks"]:
        out.append("\nDone tasks to re-read (if one still holds, or its wording changes, revise its line in tasks.md "
                   "in the same commit):")
        out += [f"- {t['task']} — {queries._short(t['title'], 80)}: {', '.join(t['files'])}" for t in r["tasks"]]
    if r["docs"]:
        out.append("\nDocs that mention these files:")
        out += [f"- {d['doc']}: {', '.join(d['files'])}" for d in r["docs"]]
    if not r["tasks"] and not r["docs"]:
        out.append("\nNothing new would become stale.")
    if r["already"]:
        out.append(f"\nAlready stale before this, and touched again: {', '.join(r['already'])}")
    if r["settled"]:
        out.append(f"\nNo longer stale with this change: {', '.join(r['settled'])}")
    if r["unknown"]:
        shown = r["unknown"][:queries.FILES_SHOWN]
        more = f" (+{len(r['unknown']) - len(shown)})" if len(r["unknown"]) > len(shown) else ""
        out.append(f"\nNot in the graph (new, or never committed), so nothing points at them: {', '.join(shown)}{more}")
    return "\n".join(out)
