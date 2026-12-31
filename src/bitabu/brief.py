"""A task's brief and its check: what a chat that takes a spec task is given, and how it knows it is done.

`bitabu claim checkout/2` takes a task, not just files. The brief is derived, never written by hand:
- routes:     the files the task names in tasks.md, and the files that implemented it (IMPLEMENTED_IN)
- done when:  the requirements it covers, and the verification command
- read first: the pitfalls and decisions in force on those files

`bitabu verify` runs the verification command and adds what only BitaBu sees: docs that mention the
changed files and were not updated, and a done task whose own lines were not revised. It reports; the
person decides. The verification command is the task's own ("verify: `…`" in its lines in tasks.md)
or the repository's (the first line of `.bitabu-verify`, committed).
"""
from __future__ import annotations

import re
import subprocess
from dataclasses import dataclass, field
from pathlib import Path

from . import owners, queries, spec_edit, worklog, writer
from .relate_client import Relate, RelateError
from .specs import TASK_LINE, requirement_refs

VERIFY_FILE = ".bitabu-verify"
VERIFY_MARK = re.compile(r"\bverify:\s*`([^`]+)`", re.I)
REQS_MARK = re.compile(r"_Requirements?:[^_\n]*_?", re.I)
TASK_KEY = re.compile(r"^[\w.-]+(?:/[\w.-]+)*/\d+[A-Za-z]?(?:\.\d+)*$")
BACKTICKED_FOLDER = re.compile(r"`((?:[\w.-]+/)+)`")
BACKTICKED_PATH = re.compile(r"`([\w./-]+\.\w+)`")
VERIFY_TIMEOUT = 15 * 60
OUTPUT_TAIL = 20          # lines of a failed command's output shown

ROUTES = """
MATCH (t:Task {key: $key})
OPTIONAL MATCH (t)-[:MENTIONS]->(m:File)
OPTIONAL MATCH (t)-[r:IMPLEMENTED_IN]->(i:File) WHERE r.via_mention OR r.shared <= 3
RETURN collect(DISTINCT m.path) + collect(DISTINCT i.path) AS paths
"""

ENTRIES = """
MATCH (e:Entry)-[:AFFECTS]->(f:File) WHERE f.path IN $paths AND e.current AND e.type IN ['pitfall', 'decision']
RETURN DISTINCT e.id AS id, e.type AS type, e.status AS status, e.text AS text
ORDER BY CASE e.type WHEN 'pitfall' THEN 0 ELSE 1 END, e.id
"""

# Files that usually change with the task's files: the rule of context_for's "changes with" (twice or more, no
# Markdown or text), from the commit history git-to-graph counted (commits of more than 50 files do not count).
COUPLED = """
MATCH (f:File)-[r:CO_CHANGED]-(o:File) WHERE f.path IN $paths AND NOT o.path IN $paths AND r.count >= 2
  AND NOT (o.path ENDS WITH '.md' OR o.path ENDS WITH '.mdx' OR o.path ENDS WITH '.txt')
RETURN o.path AS file, max(r.count) AS times ORDER BY times DESC, file LIMIT $limit
"""

# A task that names no file yet: the files that done tasks with similar words changed, by the routes rule (via a
# mention, or ticked in a commit shared by three tasks or fewer). Words, not vectors: BitaBu calls no AI model.
# $before is for measuring only (a task done later does not count); the brief passes null.
SIMILAR = """
MATCH (t:Task)
SEARCH t IN (FULLTEXT INDEX task_text FOR $words LIMIT 50) SCORE AS score
WITH t, score WHERE t.done AND t.key <> $key
MATCH (t)-[:COMPLETED_IN]->(c:Commit)
WHERE $before IS NULL OR c.authored_at < datetime($before)
MATCH (t)-[r:IMPLEMENTED_IN]->(f:File)
WHERE (r.via_mention OR r.shared <= 3)
  AND NOT (f.path ENDS WITH '.md' OR f.path ENDS WITH '.mdx' OR f.path ENDS WITH '.txt')
WITH f, sum(score) AS weight, collect(DISTINCT t.key) AS tasks
RETURN f.path AS file, weight, tasks[..3] AS because
ORDER BY weight DESC, file LIMIT $limit
"""

DOCS = """
MATCH (d:Doc)-[:MENTIONS]->(f:File) WHERE f.path IN $paths
  AND NOT (d.kind = 'spec' AND d.path ENDS WITH '/tasks.md') AND NOT d.kind IN ['worklog', 'stage']
RETURN d.path AS doc, collect(DISTINCT f.path) AS files ORDER BY doc
"""


def is_task_key(text: str) -> bool:
    return bool(TASK_KEY.match(text or ""))


@dataclass
class Brief:
    key: str
    title: str
    done: bool
    tasks_file: str
    block: str
    routes: list[str]
    requirements: list[tuple[str, str]] = field(default_factory=list)   # (key, text)
    read_first: list[dict] = field(default_factory=list)
    verify: str = ""
    verify_from: str = ""
    coupled: list[tuple[str, int]] = field(default_factory=list)       # (file, commits together)
    likely: list[tuple[str, list[str]]] = field(default_factory=list)  # (file, done tasks with similar words)
    sole: list[tuple[str, str]] = field(default_factory=list)          # (route, the one person who changed it)
    owner: str = ""                                                    # the other machine that ticks it (.bitabu-owners)


def similar_files(db: Relate, words: list[str], exclude_key: str = "", limit: int = 8,
                  before: str | None = None) -> list[tuple[str, list[str]]]:
    """The files done tasks with similar words changed, best first, each with the tasks it comes from."""
    if not words:
        return []
    rows = db.read(SIMILAR, words=" ".join(words), key=exclude_key, before=before, limit=limit)
    return [(queries.rel(r["file"]), r["because"]) for r in rows]


def likely_files(repo: Path, graph: Path, text: str, exclude_key: str = "") -> list[tuple[str, list[str]]]:
    if not graph.exists():
        return []
    try:
        with Relate(graph, read_only=True) as db:
            return similar_files(db, queries.search_words(text, 10), exclude_key)
    except RelateError:
        return []


def format_likely(likely: list[tuple[str, list[str]]]) -> str:
    return ", ".join(f"{f} (like {', '.join(because)})" for f, because in likely)


def repo_verify(repo: Path) -> str:
    try:
        lines = (repo / VERIFY_FILE).read_text(encoding="utf-8").splitlines()
    except FileNotFoundError:
        return ""
    return next((ln.strip() for ln in lines if ln.strip() and not ln.lstrip().startswith("#")), "")


def make(repo: Path, graph: Path, key: str) -> Brief:
    """The brief of task `key` (<spec>/<number>). Raises writer.LogError when there is no such task."""
    repo = repo.resolve()
    it = spec_edit.locate(repo, "task", key)
    spec = key.rsplit("/", 1)[0]
    head = TASK_LINE.match(it.block.splitlines()[0])
    done = bool(head) and head.group(2).lower() == "x"
    reqs = []
    for ref in requirement_refs(it.block):
        try:
            text = spec_edit.locate(repo, "requirement", f"{spec}/{ref}").text
            reqs.append((f"{spec}/{ref}", " ".join(text.split())))
        except writer.LogError:
            reqs.append((f"{spec}/{ref}", "(not found in requirements.md)"))
    # paths the task names (a new file is not in the graph yet); not the ones inside its verify command
    own_text = VERIFY_MARK.sub("", it.block)
    named = [writer.normalize_path(p) for p in BACKTICKED_PATH.findall(own_text)]
    routes = list(dict.fromkeys(p for p in named if "/" in p or (repo / p).is_file()))
    # a folder it names is a route only when it names no file: a whole folder is a wide thing to hold
    folders = list(dict.fromkeys(writer.normalize_path(p) for p in BACKTICKED_FOLDER.findall(own_text)))
    read_first: list[dict] = []
    coupled: list[tuple[str, int]] = []
    likely: list[tuple[str, list[str]]] = []
    sole: list[tuple[str, str]] = []
    if graph.exists():
        try:
            with Relate(graph, read_only=True) as db:
                stored = db.read(ROUTES, key=key)
                paths = [p for p in (stored[0]["paths"] if stored else []) if p]
                routes = list(dict.fromkeys(routes + [queries.rel(p) for p in paths])) or folders
                in_graph = [queries.stored(repo.name, p) for p in routes]
                read_first = db.read(ENTRIES, paths=in_graph)
                coupled = [(queries.rel(r["file"]), r["times"]) for r in db.read(COUPLED, paths=in_graph, limit=8)]
                since = queries.window_start(db)
                for f, p in zip(routes, in_graph):
                    one = queries.sole_knower(db, p, since) if since else None
                    if one:
                        sole.append((f, one["name"]))
                if not routes:         # suggestions with their reason, never routes: the chat or the person chooses
                    words = REQS_MARK.sub("", VERIFY_MARK.sub("", it.block))   # every task has that line
                    likely = similar_files(db, queries.search_words(words, 10), key)
        except RelateError:
            pass                       # the brief still has what tasks.md says
    routes = routes or folders
    own = VERIFY_MARK.search(it.block)
    verify, source = (own.group(1).strip(), "the task") if own else (repo_verify(repo), VERIFY_FILE)
    return Brief(key, it.text.strip(), done, it.path, it.block, routes, reqs, read_first,
                 verify, source if verify else "", coupled, likely, sole,
                 owners.other_owner(repo, key, it.path))


def format_coupled(coupled: list[tuple[str, int]], held: dict[str, list[dict]] | None = None) -> str:
    """`src/report.py (2 commits together), held by chat B (checkout/5)`: files that usually change with a task's."""
    from .coord import EDIT_LEASE
    parts = []
    for f, n in coupled:
        text = f"{f} ({n} commits together)"
        for c in (held or {}).get(f, []):
            task = "editing it" if c["task"] == EDIT_LEASE else c["task"]
            text += f", held by {c['who']} ({task})"
        parts.append(text)
    return "; ".join(parts)


def format_brief(b: Brief, conflicts: list[dict] | None = None, held: dict[str, list[dict]] | None = None) -> str:
    out = [f"{b.key} — {b.title} [{'done' if b.done else 'open'}] ({b.tasks_file})",
           f"  routes:     {', '.join(b.routes) if b.routes else '(the task names no file; claim the files you edit)'}"]
    if not b.routes and b.likely:
        out.append(f"  likely files: {format_likely(b.likely)} — from done tasks with similar words; claim the ones "
                   "you will edit")
    if b.coupled:
        out.append(f"  changes with: {format_coupled(b.coupled, held)}")
    if b.sole:
        out.append(f"  known by one person: {', '.join(f'{f} ({name})' for f, name in b.sole)} — ask them before a "
                   "big change")
    out.append("  done when:")
    out += [f"    {k}: {queries._short(t, 160)}" for k, t in b.requirements]
    if not b.done:
        out.append(f"    and the task is ticked in {b.tasks_file} " + (
            f"by {b.owner} ({owners.FILE}): tell it when the work is done" if b.owner else
            "(its own lines are part of the task)"))
    if b.verify:
        out.append(f"    `{b.verify}` passes (from {b.verify_from}); check with `bitabu verify`")
    else:
        out.append(f"    (no verification command: add one to {VERIFY_FILE}, or \"verify: `…`\" in the task's lines)")
    if b.read_first:
        out.append("  read first:")
        for e in b.read_first[:5]:
            state = "" if e["status"] == "confirmed" else ", proposed"
            out.append(f"    - {queries._short(e['text'], 200)} [{e['type']}{state}]")
    for c in conflicts or []:
        from .coord import warning
        out.append("  WARNING: " + warning([c]))
    return "\n".join(out)


def take(repo: Path, graph: Path, session: str, task: str, files: list[str]) -> str:
    """Claim for a chat: a spec task key takes the task's routes (plus `files`) and answers with its brief;
    anything else is a task named in a few words and needs its files."""
    from . import coord
    stage = writer.open_stage(worklog.load(repo)) or ""
    b, note = None, ""
    if is_task_key(task):
        try:
            b = make(repo, graph, task)
        except writer.LogError as exc:
            if not files:
                raise
            note = f" ({exc}; taken as a name)"
    if b is None:
        if not files:
            likely = likely_files(repo, graph, task)
            hint = f"; done tasks with similar words changed {format_likely(likely)}" if likely else ""
            raise writer.LogError("give the files, or a spec task key such as checkout/2 to take its routes" + hint)
        conflicts = coord.claim(repo, session, task, files, stage=stage)
        text = f"{session} holds {', '.join(files)} for: {task}{note}"
        return "\n".join([text] + [f"  WARNING: {coord.warning([c])}" for c in conflicts])
    take_files = list(dict.fromkeys(b.routes + [writer.normalize_path(f) for f in files]))
    if not take_files:
        hint = (f"; done tasks with similar words changed {format_likely(b.likely)}: choose the ones you will edit"
                if b.likely else "")
        raise writer.LogError(f"{task} names no file in {b.tasks_file}: give the files it will touch{hint}")
    conflicts = coord.claim(repo, session, b.key, take_files, b.title, coupled=b.coupled, stage=stage)
    held = {f: coord.holders(repo, f, session) for f, _ in b.coupled}     # a warning, never a stop
    return f"{session} takes {b.key} and holds {', '.join(take_files)}\n" + format_brief(b, conflicts, held)


# --------------------------------------------------------------------------- context
def context(db: Relate, repo: Path, path: str) -> dict:
    """context_for, plus what the graph does not have yet: commits on the file made or merged after the last build
    and, for a file the graph does not know, the log's entries in force. Nothing is built here."""
    repo = repo.resolve()
    ctx = queries.context_for(db, repo.name, path)
    file = queries.rel(ctx["file"])
    log = subprocess.run(["git", "-C", str(repo), "log", "--no-merges", "-20", "--format=%H%x1f%aI%x1f%s", "--", file],
                         capture_output=True, text=True, encoding="utf-8", errors="replace").stdout
    commits = [dict(zip(("sha", "date", "subject"), line.split("\x1f", 2))) for line in log.splitlines()]
    have = {r["sha"] for r in db.read(queries.HAS_COMMITS, shas=[c["sha"] for c in commits])} if commits else set()
    ctx["newer_commits"] = [c for c in commits if c["sha"] not in have][:5]
    if not ctx["known"]:
        ctx["entries"] = [{"id": e.id, "type": e.type, "status": e.status, "text": e.body}
                          for e in worklog.in_force(repo, file)]
    return ctx


# --------------------------------------------------------------------------- verify
def changed_files(repo: Path) -> list[str]:
    """Files that differ from HEAD in the working tree, untracked ones included (repo-relative)."""
    out = subprocess.run(["git", "-C", str(repo), "status", "--porcelain=v1", "-z", "--untracked-files=all"],
                         capture_output=True, text=True, encoding="utf-8", errors="replace").stdout
    files, parts = [], out.split("\0")
    i = 0
    while i < len(parts):
        entry = parts[i]
        if len(entry) > 3:
            files.append(entry[3:])
            if entry[0] in "RC":       # a rename is followed by its old path
                i += 1
        i += 1
    return files


def _block_at_head(repo: Path, b: Brief) -> str | None:
    out = subprocess.run(["git", "-C", str(repo), "show", f"HEAD:{b.tasks_file}"],
                         capture_output=True, text=True, encoding="utf-8", errors="replace")
    if out.returncode != 0:
        return None
    number = b.key.rsplit("/", 1)[1]
    lines = out.stdout.splitlines()
    for i, line in enumerate(lines):
        m = TASK_LINE.match(line)
        if m and m.group(3) == number:
            end = i + 1
            while end < len(lines) and not TASK_LINE.match(lines[end]) and not lines[end].startswith("#"):
                end += 1
            return "\n".join(lines[i:end])
    return None


@dataclass
class Check:
    state: str          # "ok", "failed", "check"
    text: str
    detail: str = ""


def run_command(repo: Path, command: str) -> Check:
    try:
        p = subprocess.run(command, shell=True, cwd=repo, capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=VERIFY_TIMEOUT)
    except subprocess.TimeoutExpired:
        return Check("failed", f"`{command}` did not finish in {VERIFY_TIMEOUT // 60} min")
    if p.returncode == 0:
        return Check("ok", f"`{command}` passed")
    tail = "\n".join((p.stdout + p.stderr).rstrip().splitlines()[-OUTPUT_TAIL:])
    return Check("failed", f"`{command}` failed (exit {p.returncode})", tail)


def verify(repo: Path, graph: Path, tasks: list[str], files: list[str], run=run_command) -> list[Check]:
    """Check the work of a chat: its tasks' commands, then what BitaBu knows about the files it changed."""
    from . import coord
    checks: list[Check] = []
    briefs = []
    for key in tasks:
        try:
            briefs.append(make(repo, graph, key))
        except writer.LogError as exc:
            checks.append(Check("check", f"{key}: {exc}"))
    commands = list(dict.fromkeys(b.verify for b in briefs if b.verify)) or [c for c in [repo_verify(repo)] if c]
    if not commands:
        checks.append(Check("check", f"no verification command: add one to {VERIFY_FILE}, "
                                     "or \"verify: `…`\" in the task's lines in tasks.md"))
    checks += [run(repo, c) for c in commands]

    changed = set(changed_files(repo))
    touched = sorted(f for f in changed if not files or any(coord.covers(held, f) for held in files))
    if graph.exists() and touched:
        try:
            with Relate(graph, read_only=True) as db:
                rows = db.read(DOCS, paths=[queries.stored(repo.name, f) for f in touched])
            for r in rows:
                doc = queries.rel(r["doc"])
                if doc not in changed:
                    names = ", ".join(queries.rel(f) for f in r["files"])
                    checks.append(Check("check", f"{doc} mentions {names} and was not updated"))
        except RelateError as exc:
            checks.append(Check("check", f"could not read the graph ({exc}); run `bitabu build`"))
    for b in briefs:
        mine = sorted(f for f in changed if any(coord.covers(r, f) for r in b.routes))
        if not mine:
            continue
        if not b.done:
            checks.append(Check("check", f"{b.key} is still unticked in {b.tasks_file}: " + (
                f"waiting for {b.owner} to tick it ({owners.FILE})" if b.owner else "tick it when it is done")))
        elif _block_at_head(repo, b) == b.block:
            checks.append(Check("check", f"{b.key} is ticked, but its lines in {b.tasks_file} were not revised "
                                         f"while {', '.join(mine)} changed: does its wording still hold?"
                                         + (f" {b.owner} revises it ({owners.FILE})" if b.owner else "")))
    checks += rule_checks(repo, graph)
    _, issues = worklog.check(repo)
    errors = [i for i in issues if i.level == "error"]
    checks.append(Check("failed", f"log check: {len(errors)} error{'s' if len(errors) != 1 else ''}", "\n".join(
        str(i) for i in errors[:5])) if errors else Check("ok", "log check: 0 errors"))
    return checks


def rule_checks(repo: Path, graph: Path, rules_shown: int = 3, items_shown: int = 3) -> list[Check]:
    """The team's broken rules (.bitabu-rules/), as `check` lines: a warning in verify, never a failure."""
    from . import rules
    found = rules.load(repo)
    if not found or not graph.exists():
        return []
    try:
        with Relate(graph, read_only=True) as db:
            bad = rules.broken(rules.run(db, found))
    except RelateError as exc:
        return [Check("check", f"could not run the team's rules ({exc}); run `bitabu build`")]
    out = []
    for r in bad[:rules_shown]:
        what = f"could not run: {r.error[:120]}" if r.error else ", ".join(r.items[:items_shown]) + (
            f" (+{len(r.items) - items_shown} more)" if len(r.items) > items_shown else "")
        out.append(Check("check", f"rule broken: {r.rule.name}: {what}"))
    if bad:
        out.append(Check("check", "run `bitabu rules` for all"))
    return out


def verify_session(repo: Path, graph: Path, session: str, task: str = "") -> tuple[str, bool]:
    """Verify what a chat took (or one task), and put the result on the board next to the chat."""
    from . import coord
    held = coord.mine(repo, session)
    tasks = [task] if task else list(dict.fromkeys(c["task"] for c in held if is_task_key(c["task"])))
    checks = verify(repo, graph, tasks, [] if task else [c["file"] for c in held])
    ok = passed(checks)
    if held:
        coord.record_verify(repo, session, ok)
    return format_checks(checks, tasks), ok


def passed(checks: list[Check]) -> bool:
    return not any(c.state == "failed" for c in checks)


def reverify_stale(repo: Path, graph: Path, limit: int = 10, run=run_command) -> list[tuple[dict, Check]]:
    """Run again the task's own verification command of each stale task, in the order `stale` lists them; each distinct
    command runs once. The repository's command says nothing about one task, so a task without its own is not run."""
    repo = repo.resolve()
    with Relate(graph, read_only=True) as db:
        rows = sorted(queries.stale_tasks(db), key=lambda r: (queries.task_group(r), queries._natural(r["task"])))
    results: list[tuple[dict, Check]] = []
    ran: dict[str, Check] = {}
    for r in rows[:limit]:
        try:
            own = VERIFY_MARK.search(spec_edit.locate(repo, "task", r["task"]).block)
        except writer.LogError as exc:
            results.append((r, Check("check", f"{r['task']}: {exc}")))
            continue
        if not own:
            results.append((r, Check("check", f"{r['task']} has no verify command of its own")))
            continue
        command = own.group(1).strip()
        if command not in ran:
            ran[command] = run(repo, command)
        results.append((r, ran[command]))
    return results


def format_reverify(results: list[tuple[dict, Check]]) -> tuple[str, bool]:
    """One line per stale task: ok (it still passes: re-read its wording), FAILED (it no longer passes) or check."""
    if not results:
        return "No stale task to re-run.", True
    mark = {"ok": "ok     ", "failed": "FAILED ", "check": "check  "}
    ok = all(c.state != "failed" for _, c in results)
    out = [f"Re-ran the checks of {queries._n(len(results), 'stale task')}: "
           + ("none failed" if ok else "some failed")]
    for r, c in results:
        what = {"ok": "still passes: re-read its wording", "failed": "no longer passes: look at its code",
                "check": c.text}[c.state]
        out.append(f"  {mark[c.state]}{r['task']} — {what}" + (f" ({c.text})" if c.state != "check" else ""))
        if c.detail:
            out += [f"           {line}" for line in c.detail.splitlines()]
    return "\n".join(out), ok


def format_checks(checks: list[Check], tasks: list[str]) -> str:
    mark = {"ok": "ok     ", "failed": "FAILED ", "check": "check  "}
    head = f"Verify {', '.join(tasks)}" if tasks else "Verify (no task taken: the repository's command)"
    out = [head + ": " + ("passed" if passed(checks) else "failed")]
    for c in checks:
        out.append(f"  {mark[c.state]}{c.text}")
        if c.detail:
            out += [f"           {line}" for line in c.detail.splitlines()]
    return "\n".join(out)
