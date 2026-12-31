"""Index specs and docs on top of the git graph.

Reads requirements -> design -> tasks specs (any folder holding
`requirements.md`, `design.md` or `tasks.md`) and every tracked Markdown doc.
The Markdown files stay the source of truth; this only derives facts:

- (:Spec)-[:HAS_DOC]->(:File:Doc)
- (:Spec)-[:HAS_REQUIREMENT]->(:Requirement), (:Requirement)-[:HAS_CRITERION]->(:Requirement)
- (:Spec)-[:HAS_TASK]->(:Task), (:Task)-[:SUBTASK_OF]->(:Task), (:Task)-[:COVERS]->(:Requirement)
- (:Doc|Task)-[:MENTIONS]->(:File)             paths written in the text
- (:Doc)-[:LAST_CHANGED_IN]->(:Commit)          newest commit that touched the doc
- (:Task)-[:COMPLETED_IN]->(:Commit)            the commit that ticked its box
- (:Commit)-[:REVISITED]->(:Task)              a commit that changed the task's own lines in tasks.md
- (:Task)-[:IMPLEMENTED_IN {via_commit, via_mention, shared}]->(:File)

Every :File path uses the same form as git-to-graph: "<checkout>/<git path>".
"""
from __future__ import annotations

import re
import subprocess
from dataclasses import dataclass, field
from pathlib import Path

from .gitimport import GitCommit, stored_path
from .relate_client import Relate
from .worklog import rename_map

SPEC_FILES = ("requirements.md", "design.md", "tasks.md")
DOC_SUFFIXES = (".md", ".mdx")

REQ_HEAD = re.compile(r"^#{2,4}\s+Requirement\s+(\d+[A-Za-z]?)\s*[:.\-—]?\s*(.*)$", re.I)
CRITERION = re.compile(r"^(\d+)\.\s+(.*)$")
TASK_LINE = re.compile(r"^(\s*)- \[([ xX\-])\]\*?\s+(\d+[A-Za-z]?(?:\.\d+[A-Za-z]?)*)\.?\s+(.*)$")
REQ_REFS = re.compile(r"_Requirements?:\s*([^_\n]+)_", re.I)
RANGE = re.compile(r"(\d+)\.(\d+)\s+(?:to|-|–)\s+(?:(\d+)\.)?(\d+)")
BACKTICK = re.compile(r"`([^`\n]+)`")
MD_LINK = re.compile(r"\]\(([^)\s]+)\)")
BARE_PATH = re.compile(r"(?<![\w/.`])((?:[\w.\-]+/)+[\w.\-]+\.[A-Za-z0-9]{1,6})(?![\w/])")


def git(repo: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, check=True,
                          text=True, encoding="utf-8", errors="replace").stdout


# --------------------------------------------------------------------------- parsing
@dataclass
class Requirement:
    number: str
    title: str
    text: str = ""
    criteria: dict[str, str] = field(default_factory=dict)  # "3.2" -> text


@dataclass
class Task:
    number: str
    title: str
    done: bool
    depth: int
    lines: list[str] = field(default_factory=list)

    @property
    def text(self) -> str:
        return "\n".join(self.lines)

    @property
    def parent(self) -> str | None:
        return self.number.rsplit(".", 1)[0] if "." in self.number else None


def parse_requirements(text: str) -> dict[str, Requirement]:
    reqs: dict[str, Requirement] = {}
    cur: Requirement | None = None
    crit: str | None = None
    for line in text.splitlines():
        m = REQ_HEAD.match(line)
        if m:
            cur = Requirement(m.group(1), m.group(2).strip())
            reqs[cur.number] = cur
            crit = None
            continue
        if cur is None:
            continue
        if line.startswith("#") and not line.startswith("####"):
            cur, crit = None, None  # a new section ends the requirement
            continue
        c = CRITERION.match(line)
        if c:
            crit = f"{cur.number}.{c.group(1)}"
            cur.criteria[crit] = c.group(2).strip()
        elif crit and line.startswith((" ", "\t")) and line.strip():
            cur.criteria[crit] += " " + line.strip()
        elif crit is None and line.strip():
            cur.text += (" " if cur.text else "") + line.strip()
    return reqs


def parse_tasks(text: str) -> dict[str, Task]:
    tasks: dict[str, Task] = {}
    cur: Task | None = None
    for line in text.splitlines():
        m = TASK_LINE.match(line)
        if m:
            indent, box, number, title = m.groups()
            cur = Task(number, title.strip(), box.lower() == "x", len(indent.expandtabs(2)) // 2, [line])
            tasks.setdefault(number, cur)
            continue
        if cur is not None:
            if line.startswith("#"):
                cur = None
            else:
                cur.lines.append(line)
    return tasks


def requirement_refs(text: str) -> list[str]:
    refs: list[str] = []
    for m in REQ_REFS.finditer(text):
        body = m.group(1)
        for r in RANGE.finditer(body):
            major, lo, major2, hi = r.groups()
            if major2 in (None, major):
                refs += [f"{major}.{i}" for i in range(int(lo), int(hi) + 1)]
        body = RANGE.sub(" ", body)
        refs += re.findall(r"\d+[A-Za-z]?(?:\.\d+)?", body)
    return list(dict.fromkeys(refs))


# --------------------------------------------------------------------------- mentions
class PathResolver:
    """Map a path written in a doc to a known repo path (git path, no prefix)."""

    def __init__(self, known: set[str]):
        self.known = known
        self.by_suffix: dict[str, set[str]] = {}
        for p in known:
            parts = p.split("/")
            for i in range(1, len(parts)):
                self.by_suffix.setdefault("/".join(parts[i:]), set()).add(p)

    def resolve(self, token: str, doc_dir: str) -> str | None:
        token = token.strip().strip("<>\"'").split("#", 1)[0].split("?", 1)[0]
        token = re.sub(r":\d+(?::\d+)?$", "", token).replace("\\", "/")
        if not token or token.endswith("/") or "://" in token or " " in token or "*" in token:
            return None
        while token.startswith("./"):
            token = token[2:]
        if token.startswith("/"):
            token = token.lstrip("/")
        if token in self.known:
            return token
        if doc_dir:  # relative to the doc
            parts = (doc_dir + "/" + token).split("/")
            norm: list[str] = []
            for part in parts:
                if part == "..":
                    if norm:
                        norm.pop()
                elif part not in ("", "."):
                    norm.append(part)
            joined = "/".join(norm)
            if joined in self.known:
                return joined
        if "/" in token:
            hits = self.by_suffix.get(token, set())
            if len(hits) == 1:
                return next(iter(hits))
        return None

    @staticmethod
    def bare_names(text: str) -> set[str]:
        """File names written without a folder, like `limits.py`."""
        out = set()
        for tok in BACKTICK.findall(text):
            tok = tok.strip()
            if "/" not in tok and re.fullmatch(r"\.?[\w.\-]+\.[A-Za-z0-9]{1,6}", tok):
                out.add(tok)
        return out

    def mentions(self, text: str, doc_path: str) -> set[str]:
        doc_dir = doc_path.rsplit("/", 1)[0] if "/" in doc_path else ""
        out: set[str] = set()
        tokens = BACKTICK.findall(text) + MD_LINK.findall(text) + BARE_PATH.findall(text)
        for tok in tokens:
            hit = self.resolve(tok, doc_dir)
            if hit and hit != doc_path:
                out.add(hit)
        return out


# --------------------------------------------------------------------------- history
def doc_kind(path: str, spec_dirs: set[str]) -> str:
    folder = path.rsplit("/", 1)[0] if "/" in path else ""
    name = path.rsplit("/", 1)[-1].lower()
    if folder in spec_dirs and name in SPEC_FILES:
        return "spec"
    low = path.lower()
    if low.startswith(".worklog/"):
        return "worklog"      # entries: never edited, judged by supersedes, not by dates
    if "/stages/" in "/" + low:
        return "stage"        # stage snapshots: never edited after closing
    if "/steering/" in "/" + low:
        return "steering"
    if "/adr/" in "/" + low or "/decisions/" in "/" + low:
        return "adr"
    if name.startswith("readme"):
        return "readme"
    return "doc"


def is_code(path: str) -> bool:
    return not path.lower().endswith(DOC_SUFFIXES + (".txt",))


def completions(repo: Path, tasks_path: str) -> list[tuple[str, str]]:
    """(task number, commit sha) for each box that went from [ ] to [x], oldest first."""
    shas = git(repo, "log", "--reverse", "--no-merges", "--format=%H", "--", tasks_path).split()
    done: dict[str, str] = {}
    for sha in shas:
        diff = git(repo, "show", sha, "--format=", "-U0", "--no-color", "--", tasks_path)
        before: dict[str, bool] = {}
        after: dict[str, bool] = {}
        for line in diff.splitlines():
            if line.startswith(("+++", "---")) or not line[:1] in "+-":
                continue
            m = TASK_LINE.match(line[1:])
            if m:
                (after if line[0] == "+" else before)[m.group(3)] = m.group(2).lower() == "x"
        for number, checked in after.items():
            if checked and not before.get(number, False) and number not in done:
                done[number] = sha
    return list(done.items())


HUNK = re.compile(r"^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@")


def task_spans(text: str) -> list[tuple[int, int, str]]:
    """(first line, last line, task number), 1-based: a task's own lines run until the next task or heading."""
    lines = text.splitlines()
    spans, cur, start = [], None, 0
    for i, line in enumerate(lines, 1):
        m = TASK_LINE.match(line)
        if m or line.startswith("#"):
            if cur:
                spans.append((start, i - 1, cur))
            cur, start = (m.group(3), i) if m else (None, 0)
    if cur:
        spans.append((start, len(lines), cur))
    return spans


def _tasks_in(spans: list[tuple[int, int, str]], first: int, count: int) -> set[str]:
    if count == 0:            # pure insertion or deletion: the line it sits after
        first, count = max(first, 1), 1
    last = first + count - 1
    return {n for a, b, n in spans if a <= last and first <= b}


def revisits(repo: Path, tasks_path: str) -> list[tuple[str, str]]:
    """(commit sha, task number) for every commit that changed that task's own lines in tasks.md.

    Editing tasks.md for other tasks is not a review of this one (found in a paired measurement)."""
    # not the commits that deleted it: a tasks.md removed and written again later has no text there
    shas = git(repo, "log", "--no-merges", "--diff-filter=d", "--format=%H", "--", tasks_path).split()
    out: list[tuple[str, str]] = []
    for sha in shas:
        new_spans = task_spans(git(repo, "show", f"{sha}:{tasks_path}"))
        old_text = subprocess.run(["git", "-C", str(repo), "show", f"{sha}^:{tasks_path}"], capture_output=True,
                                  text=True, encoding="utf-8", errors="replace")
        old_spans = task_spans(old_text.stdout) if old_text.returncode == 0 else []
        touched: set[str] = set()
        diff = git(repo, "show", sha, "--format=", "-U0", "--no-color", "--", tasks_path)
        for line in diff.splitlines():
            h = HUNK.match(line)
            if h:
                a, b, c, d = (int(x) if x is not None else 1 for x in h.groups())
                touched |= _tasks_in(old_spans, a, b) | _tasks_in(new_spans, c, d)
        out += [(sha, n) for n in sorted(touched)]
    return out


# --------------------------------------------------------------------------- indexing
@dataclass
class Index:
    specs: int = 0
    requirements: int = 0
    tasks: int = 0
    docs: int = 0
    mentions: int = 0
    completed_in: int = 0
    revisited: int = 0
    implemented_in: int = 0


def index_repo(db: Relate, repo: Path, history: list[GitCommit]) -> Index:
    repo = repo.resolve()
    prefix = repo.name
    sp = lambda p: stored_path(prefix, p)  # noqa: E731
    tracked = set(git(repo, "ls-files").splitlines())
    known = tracked | {p[len(prefix) + 1:] for c in history for p in c.paths}
    resolver = PathResolver(known)
    moves = rename_map(repo)
    files_of = {c.sha: [p[len(prefix) + 1:] for p in c.paths] for c in history}
    newest: dict[str, str] = {}
    for c in history:  # newest first
        for p in c.paths:
            newest.setdefault(p[len(prefix) + 1:], c.sha)

    docs = sorted(p for p in tracked if p.lower().endswith(DOC_SUFFIXES))
    spec_dirs = {p.rsplit("/", 1)[0] for p in tracked
                 if p.rsplit("/", 1)[-1] in SPEC_FILES and "/" in p}
    stats = Index()

    for stmt in ("CREATE INDEX task_key IF NOT EXISTS FOR (t:Task) ON (t.key)",
                 "CREATE INDEX requirement_key IF NOT EXISTS FOR (r:Requirement) ON (r.key)",
                 "CREATE INDEX spec_name IF NOT EXISTS FOR (s:Spec) ON (s.name)",
                 # a task that names no file yet: the done tasks with similar words (brief.SIMILAR)
                 "CREATE FULLTEXT INDEX task_text IF NOT EXISTS FOR (t:Task) ON EACH [t.title, t.text]"):
        db.write(stmt)

    # docs ------------------------------------------------------------------
    doc_rows, mention_rows, last_rows = [], [], []
    for p in docs:
        text = (repo / p).read_text(encoding="utf-8", errors="replace")
        title = next((l.lstrip("# ").strip() for l in text.splitlines() if l.startswith("# ")), "")
        doc_rows.append({"path": sp(p), "name": p.rsplit("/", 1)[-1],
                         "kind": doc_kind(p, spec_dirs), "title": title})
        for target in sorted(resolver.mentions(text, p)):
            mention_rows.append({"src": sp(p), "dst": sp(target)})
        if p in newest:
            last_rows.append({"path": sp(p), "sha": newest[p]})
    db.write_rows("UNWIND $rows AS row MERGE (d:File {path: row.path}) "
                  "ON CREATE SET d.name = row.name SET d:Doc, d.kind = row.kind, d.title = row.title",
                  doc_rows)
    db.write_rows("UNWIND $rows AS row MERGE (f:File {path: row.dst}) "
                  "ON CREATE SET f.name = split(row.dst, '/')[-1]", mention_rows)
    stats.mentions += db.write_rows("UNWIND $rows AS row MATCH (d:File {path: row.src}) "
                                    "MATCH (f:File {path: row.dst}) MERGE (d)-[:MENTIONS]->(f)",
                                    mention_rows)
    db.write_rows("UNWIND $rows AS row MATCH (d:File {path: row.path}) "
                  "MATCH (c:Commit {sha: row.sha}) MERGE (d)-[:LAST_CHANGED_IN]->(c)", last_rows)
    stats.docs = len(doc_rows)

    # specs -----------------------------------------------------------------
    for folder in sorted(spec_dirs):
        name = folder.rsplit("/", 1)[-1]
        stats.specs += 1
        db.write("MERGE (s:Spec {name: $name}) SET s.path = $path", name=name, path=sp(folder))
        db.write_rows("UNWIND $rows AS row MATCH (s:Spec {name: row.spec}) "
                      "MATCH (d:File {path: row.path}) MERGE (s)-[:HAS_DOC]->(d)",
                      [{"spec": name, "path": sp(f"{folder}/{f}")} for f in SPEC_FILES
                       if f"{folder}/{f}" in tracked])

        req_path = f"{folder}/requirements.md"
        if req_path in tracked:
            reqs = parse_requirements((repo / req_path).read_text(encoding="utf-8", errors="replace"))
            rows = []
            for r in reqs.values():
                rows.append({"key": f"{name}/{r.number}", "spec": name, "number": r.number,
                             "title": r.title, "text": r.text, "level": 1, "parent": None})
                for num, text in r.criteria.items():
                    rows.append({"key": f"{name}/{num}", "spec": name, "number": num,
                                 "title": "", "text": text, "level": 2,
                                 "parent": f"{name}/{r.number}"})
            db.write_rows("UNWIND $rows AS row MERGE (r:Requirement {key: row.key}) "
                          "SET r.spec = row.spec, r.number = row.number, r.title = row.title, "
                          "r.text = row.text, r.level = row.level "
                          "WITH r, row MATCH (s:Spec {name: row.spec}) MERGE (s)-[:HAS_REQUIREMENT]->(r)",
                          rows)
            db.write_rows("UNWIND $rows AS row MATCH (c:Requirement {key: row.key}) "
                          "MATCH (p:Requirement {key: row.parent}) MERGE (p)-[:HAS_CRITERION]->(c)",
                          [r for r in rows if r["parent"]])
            stats.requirements += len(rows)

        tasks_path = f"{folder}/tasks.md"
        if tasks_path not in tracked:
            continue
        tasks = parse_tasks((repo / tasks_path).read_text(encoding="utf-8", errors="replace"))
        stats.tasks += len(tasks)
        db.write_rows("UNWIND $rows AS row MERGE (t:Task {key: row.key}) "
                      "SET t.spec = row.spec, t.number = row.number, t.title = row.title, "
                      "t.done = row.done, t.text = row.text "
                      "WITH t, row MATCH (s:Spec {name: row.spec}) MERGE (s)-[:HAS_TASK]->(t)",
                      [{"key": f"{name}/{t.number}", "spec": name, "number": t.number,
                        "title": t.title, "done": t.done, "text": t.text} for t in tasks.values()])
        db.write_rows("UNWIND $rows AS row MATCH (c:Task {key: row.child}) "
                      "MATCH (p:Task {key: row.parent}) MERGE (c)-[:SUBTASK_OF]->(p)",
                      [{"child": f"{name}/{t.number}", "parent": f"{name}/{t.parent}"}
                       for t in tasks.values() if t.parent and t.parent in tasks])
        db.write_rows("UNWIND $rows AS row MATCH (t:Task {key: row.task}) "
                      "MATCH (r:Requirement {key: row.req}) MERGE (t)-[:COVERS]->(r)",
                      [{"task": f"{name}/{t.number}", "req": f"{name}/{ref}"}
                       for t in tasks.values() for ref in requirement_refs(t.text)])

        task_mentions = {n: resolver.mentions(t.text, tasks_path) for n, t in tasks.items()}
        rows = [{"task": f"{name}/{n}", "dst": sp(p)} for n, ps in task_mentions.items() for p in sorted(ps)]
        db.write_rows("UNWIND $rows AS row MATCH (t:Task {key: row.task}) "
                      "MATCH (f:File {path: row.dst}) MERGE (t)-[:MENTIONS]->(f)", rows)

        # completion commit and implementing files (step 0 heuristic)
        done = [(n, sha) for n, sha in completions(repo, tasks_path) if n in tasks]
        leaves = {n for n, _ in done if not any(o.startswith(n + ".") for o, _ in done)}
        per_commit: dict[str, int] = {}
        for n, sha in done:
            if n in leaves:
                per_commit[sha] = per_commit.get(sha, 0) + 1
        stats.completed_in += db.write_rows(
            "UNWIND $rows AS row MATCH (t:Task {key: row.task}) "
            "MATCH (c:Commit {sha: row.sha}) MERGE (t)-[:COMPLETED_IN]->(c)",
            [{"task": f"{name}/{n}", "sha": sha} for n, sha in done])
        stats.revisited += db.write_rows(
            "UNWIND $rows AS row MATCH (t:Task {key: row.task}) "
            "MATCH (c:Commit {sha: row.sha}) MERGE (c)-[:REVISITED]->(t)",
            [{"task": f"{name}/{n}", "sha": sha} for sha, n in revisits(repo, tasks_path) if n in tasks])
        impl = []
        for n, sha in done:
            if n not in leaves:
                continue
            # the task may name a file by its name of today, renamed since the completion commit
            moved = {moves[p] for p in files_of.get(sha, []) if p in moves and p not in tracked}
            code = {p for p in files_of.get(sha, []) if is_code(p) and not p.startswith(folder + "/")}
            mentioned = set(task_mentions.get(n, set()))
            # a bare name (`limits.py`) counts when exactly one file of the completion commit has it
            for bare in PathResolver.bare_names(tasks[n].text):
                hits = [p for p in code if p.rsplit("/", 1)[-1] == bare]
                if len(hits) == 1:
                    mentioned.add(hits[0])
            for p in sorted(code | (mentioned & known)):
                if not is_code(p):
                    continue
                impl.append({"task": f"{name}/{n}", "dst": sp(p), "via_commit": p in code or p in moved,
                             "via_mention": p in mentioned, "shared": per_commit.get(sha, 1)})
        db.write_rows("UNWIND $rows AS row MATCH (t:Task {key: row.task}) "
                      "MERGE (f:File {path: row.dst}) ON CREATE SET f.name = split(row.dst, '/')[-1] "
                      "MERGE (t)-[r:IMPLEMENTED_IN]->(f) "
                      "SET r.via_commit = row.via_commit, r.via_mention = row.via_mention, "
                      "r.shared = row.shared", impl)
        stats.implemented_in += len(impl)
    return stats
