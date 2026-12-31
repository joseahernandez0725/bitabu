"""Named questions over the graph, always with evidence (the commit that caused it).

The graph only says *what probably went stale and which commit did it*. Whether the
text is really wrong is for the agent to read and the person to approve.
"""
from __future__ import annotations

import re

from .relate_client import Relate
from .writer import STOP

# A done task whose implementing file changed after the task was ticked, and nobody revisited
# the task's own lines in tasks.md at that commit or later (editing other tasks does not count).
# strict: the file must be both in the completion commit and mentioned by the task.
# A file renamed since is followed under its new name; the commit that only moved it (the same lines) does not count.
STALE_TASKS = """
MATCH (s:Spec)-[:HAS_TASK]->(t:Task)-[:COMPLETED_IN]->(done:Commit),
      (t)-[r:IMPLEMENTED_IN]->(f:File)
MATCH (f)-[:RENAMED_TO*0..10]->(n:File)<-[:TOUCHED]-(later:Commit)
WHERE t.done AND r.via_mention AND (r.via_commit OR NOT $strict)
  AND later.authored_at > done.authored_at
  AND NOT EXISTS { MATCH (rev:Commit)-[:REVISITED]->(t) WHERE rev.authored_at >= later.authored_at }
  AND NOT EXISTS { MATCH (t)<-[:SUBTASK_OF]-(:Task) }
  AND NOT EXISTS { MATCH (:File)-[m:RENAMED_TO]->(n) WHERE m.sha = later.sha AND m.same }
WITH t, done, f, r, later, max(n.path) AS name ORDER BY later.authored_at
WITH t, done, f, r, collect(name)[-1] AS now,
     collect({sha: later.sha, date: toString(later.authored_at), subject: later.subject}) AS changes
WITH t, done, collect({file: f.path, now: now, changes: changes, shared: r.shared, own_lines: r.own_lines,
                       own_changed: r.own_changed, other_changed: r.other_changed}) AS files
OPTIONAL MATCH (t)-[:COVERS]->(req:Requirement)
RETURN t.key AS task, t.title AS title,
       {sha: done.sha, date: toString(done.authored_at), subject: done.subject} AS done_in,
       files, collect(req.key) AS requirements
ORDER BY t.key
"""

# A doc that mentions a code file changed by commits after the doc's last change.
STALE_DOCS = """
MATCH (d:Doc)-[:LAST_CHANGED_IN]->(last:Commit), (d)-[:MENTIONS]->(f:File)<-[:TOUCHED]-(later:Commit)
WHERE (d.kind <> 'spec' OR NOT d.path ENDS WITH '/tasks.md') AND NOT d.kind IN ['worklog', 'stage']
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
  AND NOT EXISTS { MATCH (rev:Commit)-[:REVISITED]->(t) WHERE rev.authored_at >= later.authored_at }
WITH t, r, done, reqs, later ORDER BY later.authored_at
WITH t, r, done, reqs, [x IN collect({sha: later.sha, date: toString(later.authored_at), subject: later.subject})
                         WHERE x.sha IS NOT NULL] AS changes
RETURN t.key AS task, t.title AS title, t.done AS done, r.via_mention AS mentioned,
       done.sha AS done_sha, size(changes) AS changed_since, changes, reqs
ORDER BY mentioned DESC, changed_since DESC, task
LIMIT $limit
"""

CONTEXT_DOCS = """
MATCH (d:Doc)-[:MENTIONS]->(f:File {path: $path})
WHERE NOT (d.kind = 'spec' AND d.path ENDS WITH '/tasks.md') AND d.kind <> 'worklog'
OPTIONAL MATCH (d)-[:LAST_CHANGED_IN]->(last:Commit)
OPTIONAL MATCH (f)<-[:TOUCHED]-(later:Commit) WHERE later.authored_at > last.authored_at
RETURN d.path AS doc, d.kind AS kind, d.title AS title, count(later) AS changed_since
ORDER BY changed_since DESC, doc LIMIT $limit
"""

CONTEXT_ENTRIES = """
MATCH (e:Entry)-[:AFFECTS]->(:File {path: $path})
WHERE e.current AND e.type IN ['pitfall', 'decision']
OPTIONAL MATCH (e)-[:RECORDED_IN]->(:File)<-[:RENAMED_TO*0..10]-(:File)<-[:TOUCHED]-(c:Commit)<-[:AUTHORED]-(p:Person)
WITH e, c, p ORDER BY c.authored_at
WITH e, [x IN collect(p.name) WHERE x IS NOT NULL] AS writers
RETURN e.id AS id, e.type AS type, e.status AS status, e.stage AS stage, e.text AS text,
       head(writers) AS written_by
ORDER BY CASE e.type WHEN 'pitfall' THEN 0 ELSE 1 END, e.date DESC, e.id
LIMIT $limit
"""

# Who knows a file: the authors of the commits that touched it, under its current path or an
# earlier one (the same renames as CONTEXT_COMMITS).
CONTEXT_PEOPLE = """
MATCH (f:File {path: $path})
OPTIONAL MATCH (old:File)-[:RENAMED_TO*1..10]->(f)
WITH f, collect(DISTINCT old) AS olds
UNWIND [f] + olds AS n
MATCH (p:Person)-[:AUTHORED]->(c:Commit)-[:TOUCHED]->(n)
WITH p, count(DISTINCT c) AS commits, max(c.authored_at) AS last
RETURN p.name AS name, commits, toString(last) AS last
ORDER BY commits DESC, last DESC, name LIMIT $limit
"""

CONTEXT_COMMITS = """
MATCH (f:File {path: $path})
OPTIONAL MATCH (old:File)-[:RENAMED_TO*1..10]->(f)
WITH f, collect(DISTINCT old) AS olds
UNWIND [f] + olds AS n
MATCH (c:Commit)-[:TOUCHED]->(n)
WITH DISTINCT c
RETURN c.sha AS sha, toString(c.authored_at) AS date, c.subject AS subject
ORDER BY c.authored_at DESC LIMIT $limit
"""

CONTEXT_COUPLED = """
MATCH (:File {path: $path})-[r:CO_CHANGED]-(o:File)
WHERE r.count >= 2
  AND NOT (o.path ENDS WITH '.md' OR o.path ENDS WITH '.mdx' OR o.path ENDS WITH '.txt')
RETURN o.path AS file, r.count AS times ORDER BY times DESC, file LIMIT $limit
"""

# The one person who changed a file in the window (renames followed, as CONTEXT_PEOPLE), only when two people or more
# worked in it: with one person in the repository every file would be "known by one person".
SOLE_KNOWER = """
MATCH (p:Person)-[:AUTHORED]->(c:Commit) WHERE c.authored_at >= datetime($since)
WITH count(DISTINCT p) AS active WHERE active >= 2
MATCH (f:File {path: $path})
OPTIONAL MATCH (old:File)-[:RENAMED_TO*1..10]->(f)
WITH f, collect(DISTINCT old) AS olds
UNWIND [f] + olds AS n
MATCH (p:Person)-[:AUTHORED]->(c:Commit)-[:TOUCHED]->(n) WHERE c.authored_at >= datetime($since)
WITH collect(DISTINCT p.name) AS people, count(DISTINCT c) AS commits
WHERE size(people) = 1
RETURN people[0] AS name, commits
"""
SOLE_DAYS = 180

# The open tasks of the spec and what each would run into now. The board stays a file: its live claims come in as
# $claims ({file, task, who}, paths in the graph's form) and are compared with each task's routes (the brief's rule) and
# the files that usually change with them (the brief's "changes with" rule), in the same query.
FREE_TASKS = """
MATCH (t:Task) WHERE NOT t.done AND NOT EXISTS { MATCH (t)<-[:SUBTASK_OF]-(:Task) }
OPTIONAL MATCH (t)-[:MENTIONS]->(m:File)
OPTIONAL MATCH (t)-[i:IMPLEMENTED_IN]->(f:File) WHERE i.via_mention OR i.shared <= 3
WITH t, collect(DISTINCT m.path) + collect(DISTINCT f.path) AS own
OPTIONAL MATCH (x:File)-[r:CO_CHANGED]-(o:File)
  WHERE x.path IN own AND NOT o.path IN own AND r.count >= 2
    AND NOT (o.path ENDS WITH '.md' OR o.path ENDS WITH '.mdx' OR o.path ENDS WITH '.txt')
WITH t, own, collect(DISTINCT o.path) AS near
RETURN t.key AS task, t.title AS title, own AS files,
       [c IN $claims WHERE c.task = t.key] AS taken,
       [c IN $claims WHERE any(p IN own WHERE p = c.file OR p STARTS WITH c.under)
                         AND c.task <> t.key] AS held,
       [c IN $claims WHERE any(p IN near WHERE p = c.file OR p STARTS WITH c.under)
                         AND c.task <> t.key] AS held_near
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


HAS_COMMITS = "MATCH (c:Commit) WHERE c.sha IN $shas RETURN c.sha AS sha"


def context_for(db: Relate, prefix: str, path: str, limit: int = 8, max_shared: int = 3) -> dict:
    p = stored(prefix, path)
    exists = db.read("MATCH (f:File {path: $path}) RETURN f.path AS p", path=p)
    return {
        "file": p,
        "known": bool(exists),
        "entries": db.read(CONTEXT_ENTRIES, path=p, limit=limit),
        "tasks": db.read(CONTEXT_TASKS, path=p, limit=limit, max_shared=max_shared),
        "docs": db.read(CONTEXT_DOCS, path=p, limit=limit),
        "recent_commits": db.read(CONTEXT_COMMITS, path=p, limit=5),
        "changes_with": db.read(CONTEXT_COUPLED, path=p, limit=5),
        "people": db.read(CONTEXT_PEOPLE, path=p, limit=3),
        "sole_knower": sole_knower(db, p),
    }


# The log by its words, in the full-text index that `bitabu build` makes (worklog.index_worklog). The index cannot
# filter inside SEARCH, so the type is filtered after; replaced entries come too, marked: that a decision changed is
# part of the answer.
SEARCH_LOG = """
MATCH (e:Entry)
SEARCH e IN (FULLTEXT INDEX entry_text FOR $words LIMIT $fetch) SCORE AS score
OPTIONAL MATCH (n:Entry)-[:SUPERSEDES]->(e)
RETURN e.id AS id, e.type AS type, e.status AS status, e.title AS title, e.date AS date,
       e.current AS current, n.id AS superseded_by, score
ORDER BY score DESC, date DESC
"""


def search_words(text: str, limit: int = 8) -> list[str]:
    """The words to search for: lower case, three letters or more, no stop words and no signs (the full-text query
    rejects `+`, `-` and `!`). The index does not join plurals, so each word brings its singular or plural too."""
    words: list[str] = []
    for w in re.findall(r"\w{3,}", (text or "").lower()):
        if w in STOP or w in words or w.isdigit():
            continue
        words.append(w)
    words = words[:limit]
    variants = [w[:-1] if w.endswith("s") and len(w) > 3 else w + "s" for w in words]
    return list(dict.fromkeys(words + variants))


def search_log(db: Relate, text: str, type_: str = "", limit: int = 10) -> list[dict]:
    words = search_words(text)
    if not words:
        return []
    rows = db.read(SEARCH_LOG, words=" ".join(words), fetch=limit * 5)
    seen, out = set(), []
    for r in rows:                       # one row per entry, even when two newer entries replace it
        if r["id"] in seen or (type_ and r["type"] != type_):
            continue
        seen.add(r["id"])
        out.append(r)
    # "was it already decided?": decisions, pitfalls and hand-overs before stages and spec changes, best first in each
    return sorted(out, key=lambda r: r["type"] in ("stage", "change"))[:limit]


def window_start(db: Relate, days: int = SOLE_DAYS) -> str | None:
    """`days` before the newest commit in the graph: the window does not depend on the day it is asked."""
    import datetime as _dt
    rows = db.read("MATCH (c:Commit) RETURN toString(max(c.authored_at)) AS last")
    last = rows[0]["last"] if rows else None
    if not last:
        return None
    newest = _dt.datetime.fromisoformat(last.replace("Z", "+00:00"))
    return (newest - _dt.timedelta(days=days)).isoformat()


def sole_knower(db: Relate, path: str, since: str | None = None) -> dict | None:
    """{name, commits} when only one person changed `path` (a stored path) in the window, else None."""
    since = since or window_start(db)
    if not since:
        return None
    rows = db.read(SOLE_KNOWER, path=path, since=since)
    return rows[0] if rows else None


# What a change to a file may reach beyond the files it usually changes with: CO_CHANGED followed one or two steps more.
# A chain is as strong as its weakest pair; a file that changes directly with the first one is left to context_for.
IMPACT = """
MATCH (f:File {path: $path})
MATCH p = (f)-[rs:CO_CHANGED*2..3]-(o:File)
WHERE length(p) <= $hops AND o <> f AND all(r IN rs WHERE r.count >= $least)
  AND none(n IN nodes(p) WHERE n.path ENDS WITH '.md' OR n.path ENDS WITH '.mdx' OR n.path ENDS WITH '.txt')
  AND NOT EXISTS { MATCH (f)-[d:CO_CHANGED]-(o) WHERE d.count >= $least }
WITH o, [n IN nodes(p) | n.path] AS way, reduce(m = 1000000, r IN rs | CASE WHEN r.count < m THEN r.count ELSE m END) AS weakest
ORDER BY size(way), weakest DESC, way
WITH o, collect({way: way, weakest: weakest})[0] AS best
RETURN o.path AS file, best.way AS way, best.weakest AS times
ORDER BY size(way), times DESC, file LIMIT $limit
"""


def impact(db: Relate, prefix: str, path: str, hops: int = 2, limit: int = 10, least: int = 2) -> dict:
    p = stored(prefix, path)
    known = bool(db.read("MATCH (f:File {path: $path}) RETURN f.path AS p", path=p))
    return {"file": rel(p), "known": known,
            "direct": [dict(r, file=rel(r["file"])) for r in db.read(CONTEXT_COUPLED, path=p, limit=limit)],
            "further": [dict(r, file=rel(r["file"]), way=[rel(w) for w in r["way"]])
                        for r in db.read(IMPACT, path=p, hops=hops, limit=limit, least=least)]}


def format_impact(r: dict) -> str:
    if not r["known"]:
        return f"{r['file']}: not in the graph (new file, or run `bitabu build`)."
    if not r["direct"]:
        return f"No code file changed together with {r['file']} twice or more, so the history says nothing about its reach."
    out = [f"What a change to {r['file']} may reach, from files changed in the same commits. {NOTE}",
           "\nUsually changes together with:"]
    out += [f"- {c['file']} ({c['times']}x)" for c in r["direct"]]
    if r["further"]:
        out.append("\nFurther away, through those (weaker evidence; the count is the weakest step):")
        out += [f"- {c['file']} ({c['times']}x), through {' -> '.join(c['way'][1:-1])}" for c in r["further"]]
    return "\n".join(out)


def free_tasks(db: Relate, prefix: str, claims: list[dict]) -> list[dict]:
    """The open tasks with what each would run into now, those with nothing in the way first. `claims` is the board's
    live claims ({file, task, who}, repo-relative paths); the answer is repo-relative too."""
    claims = [dict(c, file=stored(prefix, c["file"]), under=stored(prefix, c["file"]).rstrip("/") + "/") for c in claims]
    rows = db.read(FREE_TASKS, claims=claims)
    for r in rows:
        r["files"] = sorted(rel(p) for p in r["files"])
        for k in ("taken", "held", "held_near"):
            r[k] = sorted((dict(c, file=rel(c["file"])) for c in r[k]), key=lambda c: (c["file"], c["who"]))
    blocked = lambda r: len(r["taken"]) + len(r["held"]) + len(r["held_near"])
    return sorted(rows, key=lambda r: (blocked(r), not r["files"], _natural(r["task"])))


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
    return [int(p) if p.isdigit() else p for p in re.split(r"(\d+)", key)]


# --------------------------------------------------------------------------- text
# Text answers use repo-relative paths, the form agents pass in and edit; the graph keeps
# git-to-graph's "<checkout>/<path>" form internally.
NOTE = "Paths are relative to the repository root."


def rel(path: str) -> str:
    return path.split("/", 1)[1] if "/" in (path or "") else path


FILES_SHOWN = 10   # files listed per stale task or doc before "… N more files"


def _short(text: str, n: int = 110) -> str:
    text = " ".join((text or "").split())
    if len(text) <= n:
        return text
    cut = text[: n - 1].rsplit(" ", 1)[0]
    return cut + " …"


def _n(count: int, word: str, plural: str = "") -> str:
    return f"{count} {word if count == 1 else (plural or word + 's')}"


def _commit(c: dict, n: int = 70) -> str:
    return f"{c['sha'][:7]} {c['date'][:10]} \"{_short(c['subject'], n)}\""


def format_stale_tasks(rows: list[dict], limit: int = 20) -> str:
    if not rows:
        return "No done task has code that changed after it was ticked."
    out = [f"{_n(len(rows), 'done task')} whose code changed after {'it was' if len(rows) == 1 else 'they were'} ticked. {NOTE}"]
    counts = [sum(1 for r in rows if task_group(r) == g) for g in range(len(GROUPS))]
    if sum(1 for c in counts if c) > 1:
        out.append("By how serious: " + "; ".join(f"{c} {label}" for c, label in zip(counts, GROUP_LABELS) if c) + ".")
        # measured on 2026-12-09: an agent once stopped at the first groups, as if the rest were not stale
        out.append("Every task listed is stale; the groups only say which to check first.")
    out.append("\nCommits that left the most tasks unreviewed:")
    for c in by_cause(rows)[:5]:
        out.append(f"- {_commit(c)}: {_n(len(c['tasks']), 'task')}")
    shown = 0
    for group, heading in enumerate(GROUPS):
        tasks = [r for r in rows if task_group(r) == group]
        if not tasks or shown >= limit:
            continue
        out.append(f"\n{heading} ({len(tasks)}):")
        for r in tasks[:limit - shown]:
            shown += 1
            reqs = sorted(r["requirements"], key=_natural)
            out.append(f"\n- {r['task']} — {_short(r['title'], 80)}")
            out.append(f"  done in {r['done_in']['sha'][:7]} ({r['done_in']['date'][:10]})"
                       + (f"; covers {', '.join(reqs)}" if reqs else ""))
            for f in sorted(r["files"], key=file_group)[:FILES_SHOWN]:
                c = f["changes"][-1]
                more = f" (+{len(f['changes']) - 1} earlier)" if len(f["changes"]) > 1 else ""
                moved = f" (now {rel(f['now'])})" if f.get("now") and f["now"] != f["file"] else ""
                out.append(f"  {rel(f['file'])}{moved}: changed in {_commit(c)}{more}{_lines_note(f)}")
            if len(r["files"]) > FILES_SHOWN:
                out.append(f"  … {len(r['files']) - FILES_SHOWN} more files")
    if len(rows) > limit:
        out.append(f"\n… and {len(rows) - limit} more.")
    return "\n".join(out)


# Stale tasks by how serious the later change is, most serious first (ownlines.py judges the lines in `bitabu build`).
GROUPS = (
    "Tasks whose own lines changed",
    "Tasks ticked in a commit shared with other tasks, whose lines changed (which lines were each task's is not known)",
    "Tasks where only other parts of their files changed",
    "Tasks where only spacing, comments or the order of lines changed",
)


GROUP_LABELS = ("own lines changed", "ticked in a shared commit", "only other parts changed",
                "only spacing, comments or order changed")


def file_group(f: dict) -> int:
    if f.get("own_changed") is None:
        return 0                    # not judged (the file was not there when the task was ticked): never downgraded
    if f["own_changed"]:
        return 1 if (f.get("shared") or 1) > 1 else 0
    return 2 if f.get("other_changed") else 3


def task_group(row: dict) -> int:
    return min(file_group(f) for f in row["files"])


def gate(rows: list[dict]) -> bool:
    """Something for `bitabu stale --gate` to stop on: a task whose only change is spacing, comments or the order of
    lines is still listed, but does not stop a pipeline."""
    return any("task" not in r or task_group(r) < len(GROUPS) - 1 for r in rows)


def _lines_note(f: dict) -> str:
    if f.get("own_changed") is None:
        return ""
    if f["own_changed"]:
        return f"; {f['own_changed']} of the task's {_n(f['own_lines'], 'line')} changed"
    if f.get("other_changed"):
        return f"; the task's {_n(f['own_lines'], 'line')} did not change, {_n(f['other_changed'], 'other line')} did"
    return "; only spacing, comments or the order of lines changed"


def format_stale_docs(rows: list[dict], limit: int = 15) -> str:
    if not rows:
        return "No doc mentions a file that changed after the doc."
    out = [f"{_n(len(rows), 'doc')} {'mentions' if len(rows) == 1 else 'mention'} files that changed after the doc was last edited. {NOTE}"]
    for r in rows[:limit]:
        out.append(f"\n- {rel(r['doc'])} ({r['kind']}), last edited {r['last_changed']['sha'][:7]} "
                   f"{r['last_changed']['date'][:10]}; {_n(r['weight'], 'later change')}")
        for f in r["files"][:FILES_SHOWN]:
            out.append(f"  {rel(f['file'])}: latest {_commit(f['changes'][-1])}")
        if len(r["files"]) > FILES_SHOWN:
            out.append(f"  … {len(r['files']) - FILES_SHOWN} more files")
    if len(rows) > limit:
        out.append(f"\n… and {len(rows) - limit} more.")
    return "\n".join(out)


def format_context(ctx: dict, req_text: int = 4, req_chars: int = 260) -> str:
    newer = ctx.get("newer_commits") or []
    if not ctx["known"] and not newer and not ctx["entries"]:
        return f"{rel(ctx['file'])}: not in the graph (new file, or run `bitabu build`)."
    out = [f"Context for {rel(ctx['file'])}. {NOTE}"]
    if not ctx["known"]:
        out.append("\nNot in the graph yet: this comes from git and the log. Run `bitabu build` for its tasks and docs.")
    if newer:
        out.append("\nCommits on it that the graph does not have yet (run `bitabu build`):")
        out += [f"- {_commit(c)}" for c in newer]
    for kind, heading in (("pitfall", "Pitfalls (read before editing):"), ("decision", "Decisions in force:")):
        rows = [e for e in ctx.get("entries", []) if e["type"] == kind]
        if rows:
            out.append(f"\n{heading}")
            for e in rows:
                state = "" if e["status"] == "confirmed" else " (proposed, not approved yet)"
                by = f", written by {e['written_by']}" if e.get("written_by") else ""
                out.append(f"- {_short(e['text'], 300)} [{e['id']}{state}{by}]")
    if ctx["tasks"]:
        out.append("\nTasks that implement it:")
        for t in ctx["tasks"]:
            state = "done" if t["done"] else "open"
            out.append(f"- {t['task']} [{state}] {_short(t['title'], 80)}")
            if t["done"] and t["changed_since"]:
                shas = ", ".join(_commit(c, 60) for c in t["changes"][-3:])
                out.append(f"  WARNING: this file changed after the task was done, in {shas}"
                           + (f" (+{t['changed_since'] - 3} earlier)" if t["changed_since"] > 3 else "")
                           + ". Check the requirements below still hold.")
            reqs = sorted([q for q in t["reqs"] if q["key"]], key=lambda q: _natural(q["key"]))
            for req in reqs[:req_text]:
                out.append(f"    {req['key']}: {_short(req['text'], req_chars)}")
            if len(reqs) > req_text:
                out.append(f"    also covers: {', '.join(q['key'] for q in reqs[req_text:])}")
    if ctx["docs"]:
        out.append("\nDocs that mention it:")
        for d in ctx["docs"]:
            flag = (f" — may be stale ({_n(d['changed_since'], 'later change')} to this file)"
                    if d["changed_since"] and d["kind"] != "stage" else "")
            out.append(f"- {rel(d['doc'])} ({d['kind']}){flag}")
    if ctx["recent_commits"]:
        out.append("\nRecent commits:")
        out += [f"- {_commit(c, 90)}" for c in ctx["recent_commits"]]
    if ctx["changes_with"]:
        out.append("\nUsually changes together with:")
        out += [f"- {rel(c['file'])} ({c['times']}x)" for c in ctx["changes_with"]]
    if ctx.get("people"):
        out.append("\nWho knows it (most commits on it):")
        out += [f"- {p['name']}: {_n(p['commits'], 'commit')}, latest {p['last'][:10]}" for p in ctx["people"]]
    if ctx.get("sole_knower"):
        out.append(f"- Only {ctx['sole_knower']['name']} changed it in the last {SOLE_DAYS} days of the history: ask "
                   "them before a big change, or do it together.")
    return "\n".join(out)


def format_free_tasks(rows: list[dict], limit: int = 20) -> str:
    if not rows:
        return "The spec has no open task."
    free = [r for r in rows if r["files"] and not (r["taken"] or r["held"] or r["held_near"])]
    out = [f"{_n(len(rows), 'open task')}, {len(free)} with nothing in the way. {NOTE}",
           "Chats on this machine only; which files change together is from the last bitabu build."]
    for r in rows[:limit]:
        if r["taken"]:
            state = "taken by " + ", ".join(dict.fromkeys(c["who"] for c in r["taken"]))
        elif r["held"] or r["held_near"]:
            state = "in the way"
        elif not r["files"]:
            state = "no files to compare (it names none)"
        else:
            state = "free"
        out.append(f"\n- {r['task']} — {_short(r['title'], 80)}: {state}")
        if r["files"]:
            out.append(f"  its files: {', '.join(r['files'][:FILES_SHOWN])}")
        out += [f"  {c['file']} is held by {c['who']} ({c['task']})" for c in r["held"]]
        out += [f"  {c['file']}, which usually changes with its files, is held by {c['who']} ({c['task']})"
                for c in r["held_near"]]
    if len(rows) > limit:
        out.append(f"\n… and {len(rows) - limit} more.")
    return "\n".join(out)


def format_search(rows: list[dict], words: list[str]) -> str:
    asked = " ".join(words[:len(words) // 2 or 1]) if words else ""
    if not rows:
        return f'No log entry matches "{asked}". If the log changed, run `bitabu build`.'
    out = [f'{_n(len(rows), "log entry", "log entries")} {"matches" if len(rows) == 1 else "match"} "{asked}", '
           "best first (from the last bitabu build):"]
    for r in rows:
        state = r["status"] + ("" if r["current"] else ", not in force")
        line = f"- [{r['type']}, {state}] {_short(r['title'], 90)} ({r['id']})"
        if r["superseded_by"]:
            line += f", superseded by {r['superseded_by']}"
        out.append(line)
    return "\n".join(out)
