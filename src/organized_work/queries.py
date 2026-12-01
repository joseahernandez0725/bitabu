"""Named questions over the graph, always with evidence (the commit that caused it).

The graph only says *what probably went stale and which commit did it*. Whether the
text is really wrong is for the agent to read and the person to approve.
"""
from __future__ import annotations

from .relate_client import Relate

# A done task whose implementing file changed after the task was ticked, by a commit
# that did not touch that spec's tasks.md (so nobody revisited the task).
# strict: the file must be both in the completion commit and mentioned by the task.
STALE_TASKS = """
MATCH (s:Spec)-[:HAS_TASK]->(t:Task)-[:COMPLETED_IN]->(done:Commit),
      (t)-[r:IMPLEMENTED_IN]->(f:File)<-[:TOUCHED]-(later:Commit)
WHERE t.done AND r.via_mention AND (r.via_commit OR NOT $strict)
  AND later.authored_at > done.authored_at
  AND NOT EXISTS { MATCH (later)-[:TOUCHED]->(:File {path: s.path + '/tasks.md'}) }
  AND NOT EXISTS { MATCH (t)<-[:SUBTASK_OF]-(:Task) }
WITH t, done, f, later ORDER BY later.authored_at
WITH t, done, f, collect({sha: later.sha, date: toString(later.authored_at), subject: later.subject}) AS changes
WITH t, done, collect({file: f.path, changes: changes}) AS files
OPTIONAL MATCH (t)-[:COVERS]->(req:Requirement)
RETURN t.key AS task, t.title AS title,
       {sha: done.sha, date: toString(done.authored_at), subject: done.subject} AS done_in,
       files, collect(req.key) AS requirements
ORDER BY t.key
"""

# A doc that mentions a code file changed by commits after the doc's last change.
STALE_DOCS = """
MATCH (d:Doc)-[:LAST_CHANGED_IN]->(last:Commit), (d)-[:MENTIONS]->(f:File)<-[:TOUCHED]-(later:Commit)
WHERE d.kind <> 'spec' OR NOT d.path ENDS WITH '/tasks.md'
WITH d, last, f, later
WHERE later.authored_at > last.authored_at
  AND NOT (f.path ENDS WITH '.md' OR f.path ENDS WITH '.mdx' OR f.path ENDS WITH '.txt')
WITH d, last, f, later ORDER BY later.authored_at
WITH d, last, f, collect({sha: later.sha, date: toString(later.authored_at), subject: later.subject}) AS changes
WITH d, last, collect({file: f.path, changes: changes}) AS files,
     sum(size(changes)) AS weight
RETURN d.path AS doc, d.kind AS kind, d.title AS title,
       {sha: last.sha, date: toString(last.authored_at)} AS last_changed, files, weight
ORDER BY weight DESC, doc
"""

CONTEXT_TASKS = """
MATCH (s:Spec)-[:HAS_TASK]->(t:Task)-[r:IMPLEMENTED_IN]->(f:File {path: $path})
WHERE r.via_mention OR r.shared <= $max_shared
OPTIONAL MATCH (t)-[:COMPLETED_IN]->(done:Commit)
OPTIONAL MATCH (t)-[:COVERS]->(req:Requirement)
WITH s, t, r, done, collect({key: req.key, text: coalesce(req.title, '') + ' ' + coalesce(req.text, '')}) AS reqs
OPTIONAL MATCH (f2:File {path: $path})<-[:TOUCHED]-(later:Commit)
WHERE done IS NOT NULL AND later.authored_at > done.authored_at
  AND NOT EXISTS { MATCH (later)-[:TOUCHED]->(:File {path: s.path + '/tasks.md'}) }
RETURN t.key AS task, t.title AS title, t.done AS done, r.via_mention AS mentioned,
       done.sha AS done_sha, count(later) AS changed_since, reqs
ORDER BY mentioned DESC, changed_since DESC, task
LIMIT $limit
"""

CONTEXT_DOCS = """
MATCH (d:Doc)-[:MENTIONS]->(f:File {path: $path})
WHERE NOT (d.kind = 'spec' AND d.path ENDS WITH '/tasks.md')
OPTIONAL MATCH (d)-[:LAST_CHANGED_IN]->(last:Commit)
OPTIONAL MATCH (f)<-[:TOUCHED]-(later:Commit) WHERE later.authored_at > last.authored_at
RETURN d.path AS doc, d.kind AS kind, d.title AS title, count(later) AS changed_since
ORDER BY changed_since DESC, doc LIMIT $limit
"""

CONTEXT_COMMITS = """
MATCH (c:Commit)-[:TOUCHED]->(:File {path: $path})
RETURN c.sha AS sha, toString(c.authored_at) AS date, c.subject AS subject
ORDER BY c.authored_at DESC LIMIT $limit
"""

CONTEXT_COUPLED = """
MATCH (:File {path: $path})-[r:CO_CHANGED]-(o:File)
WHERE r.count >= 2
  AND NOT (o.path ENDS WITH '.md' OR o.path ENDS WITH '.mdx' OR o.path ENDS WITH '.txt')
RETURN o.path AS file, r.count AS times ORDER BY times DESC, file LIMIT $limit
"""


def stale_tasks(db: Relate, strict: bool = True) -> list[dict]:
    return db.read(STALE_TASKS, strict=strict)


def stale_docs(db: Relate) -> list[dict]:
    return db.read(STALE_DOCS)


def stored(prefix: str, path: str) -> str:
    path = path.replace("\\", "/")
    while path.startswith("./"):
        path = path[2:]
    path = path.lstrip("/")
    return path if path.startswith(prefix + "/") else f"{prefix}/{path}"


def context_for(db: Relate, prefix: str, path: str, limit: int = 8, max_shared: int = 3) -> dict:
    p = stored(prefix, path)
    exists = db.read("MATCH (f:File {path: $path}) RETURN f.path AS p", path=p)
    return {
        "file": p,
        "known": bool(exists),
        "tasks": db.read(CONTEXT_TASKS, path=p, limit=limit, max_shared=max_shared),
        "docs": db.read(CONTEXT_DOCS, path=p, limit=limit),
        "recent_commits": db.read(CONTEXT_COMMITS, path=p, limit=5),
        "changes_with": db.read(CONTEXT_COUPLED, path=p, limit=5),
    }


def by_cause(rows: list[dict]) -> list[dict]:
    """Group stale tasks by the commit that changed their files (the evidence)."""
    causes: dict[str, dict] = {}
    for r in rows:
        for f in r["files"]:
            for c in f["changes"]:
                entry = causes.setdefault(c["sha"], {**c, "tasks": set()})
                entry["tasks"].add(r["task"])
    return sorted(causes.values(), key=lambda c: (-len(c["tasks"]), c["date"]))


def _natural(key: str):
    import re
    return [int(p) if p.isdigit() else p for p in re.split(r"(\d+)", key)]


# --------------------------------------------------------------------------- text
def _short(text: str, n: int = 110) -> str:
    text = " ".join((text or "").split())
    return text if len(text) <= n else text[: n - 1] + "…"


def format_stale_tasks(rows: list[dict], limit: int = 20) -> str:
    if not rows:
        return "No done task has code that changed after it was ticked."
    out = [f"{len(rows)} done tasks whose code changed after they were ticked."]
    causes = by_cause(rows)
    out.append("\nCommits that left the most tasks unreviewed:")
    for c in causes[:5]:
        out.append(f"- {c['sha'][:7]} {c['date'][:10]} \"{_short(c['subject'], 70)}\": {len(c['tasks'])} tasks")
    out.append("\nTasks:")
    for r in rows[:limit]:
        reqs = sorted(r["requirements"], key=_natural)
        out.append(f"\n- {r['task']} — {_short(r['title'], 80)}")
        out.append(f"  done in {r['done_in']['sha'][:7]} ({r['done_in']['date'][:10]})"
                   + (f"; covers {', '.join(reqs[:6])}" if reqs else ""))
        for f in r["files"][:3]:
            c = f["changes"][-1]
            more = f" (+{len(f['changes']) - 1} more)" if len(f["changes"]) > 1 else ""
            out.append(f"  {f['file']}: changed in {c['sha'][:7]} {c['date'][:10]} \"{_short(c['subject'], 70)}\"{more}")
    if len(rows) > limit:
        out.append(f"\n… and {len(rows) - limit} more.")
    return "\n".join(out)


def format_stale_docs(rows: list[dict], limit: int = 15) -> str:
    if not rows:
        return "No doc mentions a file that changed after the doc."
    out = [f"{len(rows)} docs mention files that changed after the doc was last edited:"]
    for r in rows[:limit]:
        out.append(f"\n- {r['doc']} ({r['kind']}), last edited {r['last_changed']['sha'][:7]} "
                   f"{r['last_changed']['date'][:10]}; {r['weight']} later changes")
        for f in r["files"][:3]:
            c = f["changes"][-1]
            out.append(f"  {f['file']}: latest {c['sha'][:7]} {c['date'][:10]} \"{_short(c['subject'], 70)}\"")
        if len(r["files"]) > 3:
            out.append(f"  … {len(r['files']) - 3} more files")
    if len(rows) > limit:
        out.append(f"\n… and {len(rows) - limit} more.")
    return "\n".join(out)


def format_context(ctx: dict) -> str:
    if not ctx["known"]:
        return f"{ctx['file']}: not in the graph (new file, or run `ow build`)."
    out = [f"Context for {ctx['file']}"]
    if ctx["tasks"]:
        out.append("\nTasks that implement it:")
        for t in ctx["tasks"]:
            flag = f" — WARNING: changed {t['changed_since']}x since done" if t["done"] and t["changed_since"] else ""
            state = "done" if t["done"] else "open"
            out.append(f"- {t['task']} [{state}] {_short(t['title'], 80)}{flag}")
            for req in sorted([q for q in t["reqs"] if q["key"]], key=lambda q: _natural(q["key"]))[:3]:
                out.append(f"    {req['key']}: {_short(req['text'], 100)}")
    if ctx["docs"]:
        out.append("\nDocs that mention it:")
        for d in ctx["docs"]:
            flag = f" — may be stale ({d['changed_since']} later changes)" if d["changed_since"] else ""
            out.append(f"- {d['doc']} ({d['kind']}){flag}")
    if ctx["recent_commits"]:
        out.append("\nRecent commits:")
        out += [f"- {c['sha'][:7]} {c['date'][:10]} {_short(c['subject'], 90)}" for c in ctx["recent_commits"]]
    if ctx["changes_with"]:
        out.append("\nUsually changes together with:")
        out += [f"- {c['file']} ({c['times']}x)" for c in ctx["changes_with"]]
    return "\n".join(out)
