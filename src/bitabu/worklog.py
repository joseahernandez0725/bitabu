"""Read and verify `.worklog/`: what cannot be derived from the code.

One Markdown file per entry, never edited, born `proposed`. The code checks what
a person should not have to: ids, paths, links and states. Paths in `affects`
are followed through git renames, because entries are never rewritten.
"""
from __future__ import annotations

import re
import subprocess
from dataclasses import dataclass, field
from pathlib import Path

WORKLOG_DIR = ".worklog"
TYPES = {"stage": "stages", "decision": "decisions", "pitfall": "pitfalls", "handover": "handovers",
         "change": "changes"}
STATUSES = {"stage": {"open", "closed"}, "decision": {"proposed", "confirmed"},
            "pitfall": {"proposed", "confirmed"}, "handover": {"proposed", "confirmed"},
            "change": {"proposed", "confirmed", "rejected"}}   # change: new wording for a spec item
STAGE_NAME = re.compile(r"^STAGE_\d{2}[A-Z]?$")
STAGE_ID = re.compile(r"^\d{4}-\d{2}-\d{2}-(.+?)-(stage-\d{2}[a-z]?)(?:-|$)")
ID_SHAPE = re.compile(r"^(\d{4}-\d{2}-\d{2})-([a-z0-9][a-z0-9\-]*?)-([a-z0-9][a-z0-9\-]*)$")


@dataclass
class Entry:
    path: str                      # repo-relative path of the entry file
    id: str = ""
    type: str = ""
    status: str = ""
    stage: str = ""
    affects: list[str] = field(default_factory=list)
    supersedes: str = ""
    body: str = ""
    crlf: bool = False
    target: str = ""               # change: "<requirement|task> <spec>/<number>"
    evidence: str = ""             # change: the commit that made the old text untrue, if known

    @property
    def title(self) -> str:
        return next((l.strip() for l in self.body.splitlines() if l.strip()), "")

    @property
    def date(self) -> str:
        m = re.match(r"^(\d{4}-\d{2}-\d{2})", self.id)
        return m.group(1) if m else ""

    @property
    def machine(self) -> str:
        """The machine that wrote a stage entry, from its id (<date>-<machine>-stage-<NN>-…); "" for other types."""
        m = STAGE_ID.match(self.id) if self.type == "stage" else None
        return m.group(1) if m else ""


@dataclass
class Issue:
    level: str        # "error" | "warning" | "note"
    entry: str        # entry id or file
    message: str

    def __str__(self) -> str:
        return f"{self.level}: {self.entry}: {self.message}"


@dataclass
class Worklog:
    entries: dict[str, Entry]
    issues: list[Issue]
    renamed: dict[str, str]          # old path -> current path, for affects that moved

    @property
    def superseded(self) -> set[str]:
        return {e.supersedes for e in self.entries.values() if e.supersedes}

    def current(self, entry_id: str) -> bool:
        return entry_id not in self.superseded

    def resolve(self, path: str) -> str:
        return self.renamed.get(path, path)

    def closed_stages(self) -> set[str]:
        return {e.stage for e in self.entries.values() if e.type == "stage" and e.status == "closed"}

    @property
    def errors(self) -> list[Issue]:
        return [i for i in self.issues if i.level == "error"]


# --------------------------------------------------------------------------- parsing
def parse_entry(text: str, path: str) -> Entry:
    entry = Entry(path=path, crlf="\r\n" in text)
    text = text.replace("\r\n", "\n")
    m = re.match(r"^---\n(.*?)\n---\n?(.*)$", text, re.S)
    if not m:
        return entry
    front, entry.body = m.group(1), m.group(2).strip()
    key = None
    for line in front.splitlines():
        item = re.match(r"^\s+-\s+(.*)$", line)
        if item and key == "affects":
            entry.affects.append(item.group(1).strip())
            continue
        kv = re.match(r"^([a-z_]+):\s*(.*)$", line)
        if kv:
            key, value = kv.group(1), kv.group(2).strip()
            if key in ("id", "type", "status", "stage", "supersedes", "target", "evidence"):
                setattr(entry, key, value)
    return entry


def rename_map(repo: Path) -> dict[str, str]:
    """Every path git saw renamed, mapped to the path it has today (chains followed)."""
    out = subprocess.run(["git", "-C", str(repo), "log", "-M", "--reverse", "--name-status",
                          "--format=", "--diff-filter=R"],
                         capture_output=True, text=True, encoding="utf-8", errors="replace").stdout
    moves: dict[str, str] = {}
    for line in out.splitlines():
        parts = line.split("\t")
        if len(parts) == 3 and parts[0].startswith("R"):
            moves[parts[1]] = parts[2]
    resolved = {}
    for old in moves:
        new, seen = moves[old], {old}
        while new in moves and new not in seen:
            seen.add(new)
            new = moves[new]
        resolved[old] = new
    return resolved


def branch_files(repo: Path, folder: str = "") -> dict[str, str]:
    """Every file on every branch git knows here, local and remote as last fetched: path -> one branch that has it."""
    run = lambda *args: subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True,  # noqa: E731
                                       encoding="utf-8", errors="replace").stdout
    files: dict[str, str] = {}
    seen: set[str] = set()
    for line in run("for-each-ref", "--format=%(objectname) %(refname:short)", "refs/heads", "refs/remotes").splitlines():
        sha, _, branch = line.partition(" ")
        if sha in seen:                      # two branches on the same commit have the same files
            continue
        seen.add(sha)
        for path in run("ls-tree", "-r", "-z", "--full-tree", "--name-only", sha, *([folder] if folder else [])).split("\0"):
            if path:
                files.setdefault(path, branch)
    return files


def in_force(repo: Path, path: str) -> list[Entry]:
    """Pitfalls and decisions in force on a file, read from the log without the graph, following the renames git saw
    since the entry was written."""
    wl = load(repo)
    return [e for e in sorted(wl.entries.values(), key=lambda e: (e.type != "pitfall", e.id))
            if e.type in ("pitfall", "decision") and wl.current(e.id)
            and path in {wl.resolve(a) for a in e.affects}]


def tracked_files(repo: Path, include_untracked: bool = False) -> set[str]:
    """Files git knows; with include_untracked, also new files not ignored (a new entry may cite them)."""
    args = ["git", "-C", str(repo), "ls-files", "--cached"]
    if include_untracked:
        args += ["--others", "--exclude-standard"]
    out = subprocess.run(args, capture_output=True, text=True, encoding="utf-8", errors="replace").stdout
    return set(out.splitlines())


def load(repo: Path) -> Worklog:
    repo = repo.resolve()
    root = repo / WORKLOG_DIR
    entries: dict[str, Entry] = {}
    issues: list[Issue] = []
    if not root.is_dir():
        return Worklog({}, [], {})
    files = tracked_files(repo, include_untracked=True)
    moves = rename_map(repo)
    renamed: dict[str, str] = {}

    for f in sorted(root.rglob("*.md")):
        if f.name.lower() == "readme.md":
            continue
        rel = f.relative_to(repo).as_posix()
        e = parse_entry(f.read_text(encoding="utf-8", errors="replace"), rel)
        label = e.id or rel
        if not e.id:
            issues.append(Issue("error", rel, "no front matter or no id"))
            continue
        if e.id in entries:
            issues.append(Issue("error", e.id, f"duplicate id (also in {entries[e.id].path})"))
            continue
        entries[e.id] = e
        if f.stem != e.id:
            issues.append(Issue("error", label, f"id does not match the file name ({f.name})"))
        if not ID_SHAPE.match(e.id):
            issues.append(Issue("error", label, "id is not <date>-<machine>-<topic>"))
        if e.type not in TYPES:
            issues.append(Issue("error", label, f"unknown type '{e.type}'"))
        else:
            if e.status not in STATUSES[e.type]:
                issues.append(Issue("error", label, f"status '{e.status}' is not one of "
                                                    f"{', '.join(sorted(STATUSES[e.type]))}"))
            if f.parent.name != TYPES[e.type]:
                issues.append(Issue("error", label, f"a {e.type} belongs in {WORKLOG_DIR}/{TYPES[e.type]}/"))
        if not STAGE_NAME.match(e.stage):
            issues.append(Issue("error", label, f"stage '{e.stage}' is not STAGE_<NN>[letter]"))
        if e.crlf:
            issues.append(Issue("warning", label, "CRLF line endings (the log uses LF on every machine)"))
        for a in e.affects:
            if a in files:
                continue
            if a in moves and moves[a] in files:
                renamed[a] = moves[a]
                issues.append(Issue("note", label, f"affects {a} -> renamed to {moves[a]}"))
            else:
                issues.append(Issue("error", label, f"affects {a}, which does not exist"))

    for e in entries.values():
        if e.supersedes and e.supersedes not in entries:
            issues.append(Issue("error", e.id, f"supersedes {e.supersedes}, which does not exist"))
        if e.supersedes == e.id:
            issues.append(Issue("error", e.id, "supersedes itself"))

    wl = Worklog(entries, issues, renamed)
    closed = wl.closed_stages()
    for e in entries.values():
        if e.status == "proposed" and wl.current(e.id) and e.stage in closed:
            issues.append(Issue("error", e.id, f"still proposed, but {e.stage} is closed"))
    return wl


def citations(repo: Path, wl: Worklog) -> list[Issue]:
    """Docs that cite an entry by id after it was superseded."""
    issues = []
    if not wl.superseded:
        return issues
    repo = repo.resolve()
    for p in sorted(tracked_files(repo)):
        if not p.lower().endswith((".md", ".mdx")) or p.startswith(WORKLOG_DIR + "/"):
            continue
        try:
            text = (repo / p).read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        for old in sorted(wl.superseded):
            if old not in text:
                continue
            by = next(e.id for e in wl.entries.values() if e.supersedes == old)
            # a line that names the replacement too ("new supersedes old") is a record, not a stale citation
            if all(by in line for line in text.splitlines() if old in line):
                continue
            if "/stages/" in "/" + p.lower():
                # a closed stage's snapshot is never edited: citing what was later superseded is expected
                issues.append(Issue("note", p, f"snapshot cites {old}, since superseded by {by}"))
            else:
                issues.append(Issue("warning", p, f"cites {old}, superseded by {by}"))
    return issues


def check(repo: Path) -> tuple[Worklog, list[Issue]]:
    wl = load(repo)
    return wl, wl.issues + citations(repo, wl)


def index_renames(db, repo: Path) -> int:
    """(:File old)-[:RENAMED_TO]->(:File new) for every rename git saw, so history survives a move."""
    prefix = repo.resolve().name
    out = subprocess.run(["git", "-C", str(repo), "log", "-M", "--reverse", "--name-status",
                          "--format=", "--diff-filter=R"],
                         capture_output=True, text=True, encoding="utf-8", errors="replace").stdout
    rows = [{"old": f"{prefix}/{p[1]}", "new": f"{prefix}/{p[2]}"}
            for p in (line.split("\t") for line in out.splitlines()) if len(p) == 3]
    return db.write_rows("UNWIND $rows AS row "
                         "MERGE (o:File {path: row.old}) ON CREATE SET o.name = split(row.old, '/')[-1] "
                         "MERGE (n:File {path: row.new}) ON CREATE SET n.name = split(row.new, '/')[-1] "
                         "MERGE (o)-[:RENAMED_TO]->(n)", rows)


def index_worklog(db, repo: Path, wl: Worklog) -> int:
    """(:Entry:Decision|Pitfall|Stage|Handover) with AFFECTS, SUPERSEDES and RECORDED_IN."""
    prefix = repo.resolve().name
    sp = lambda p: f"{prefix}/{p}"  # noqa: E731
    db.write("CREATE INDEX entry_id IF NOT EXISTS FOR (e:Entry) ON (e.id)")
    labels = {"decision": "Decision", "pitfall": "Pitfall", "stage": "Stage", "handover": "Handover",
              "change": "Change"}
    total = 0
    for type_, label in labels.items():
        rows = [{"id": e.id, "type": e.type, "status": e.status, "stage": e.stage, "title": e.title,
                 "text": e.body, "date": e.date, "current": wl.current(e.id), "path": sp(e.path)}
                for e in wl.entries.values() if e.type == type_]
        total += db.write_rows(
            f"UNWIND $rows AS row MERGE (e:Entry {{id: row.id}}) SET e:{label}, e.type = row.type, "
            "e.status = row.status, e.stage = row.stage, e.title = row.title, e.text = row.text, "
            "e.date = row.date, e.current = row.current "
            "MERGE (f:File {path: row.path}) ON CREATE SET f.name = split(row.path, '/')[-1] "
            "MERGE (e)-[:RECORDED_IN]->(f)", rows)
    db.write_rows("UNWIND $rows AS row MATCH (e:Entry {id: row.id}) "
                  "MERGE (f:File {path: row.path}) ON CREATE SET f.name = split(row.path, '/')[-1] "
                  "MERGE (e)-[r:AFFECTS]->(f) SET r.written_as = row.written_as",
                  [{"id": e.id, "path": sp(wl.resolve(a)), "written_as": a}
                   for e in wl.entries.values() for a in e.affects])
    db.write_rows("UNWIND $rows AS row MATCH (n:Entry {id: row.new}) MATCH (o:Entry {id: row.old}) "
                  "MERGE (n)-[:SUPERSEDES]->(o)",
                  [{"new": e.id, "old": e.supersedes} for e in wl.entries.values()
                   if e.supersedes in wl.entries])
    # the log searched by its words (bitabu log search, search_log): a Relate full-text index, no embeddings
    db.write("CREATE FULLTEXT INDEX entry_text IF NOT EXISTS FOR (e:Entry) ON EACH [e.title, e.text]")
    return total


def format_check(wl: Worklog, issues: list[Issue], verbose: bool = False) -> str:
    counts: dict[str, int] = {}
    for e in wl.entries.values():
        counts[e.type] = counts.get(e.type, 0) + 1
    open_stages = sorted({e.stage for e in wl.entries.values() if e.type == "stage" and e.status == "open"}
                         - wl.closed_stages())
    proposed = sorted(e.id for e in wl.entries.values() if e.status == "proposed" and wl.current(e.id))
    lines = [f"{len(wl.entries)} entries: " + ", ".join(f"{n} {t}s" for t, n in sorted(counts.items())),
             f"open stages: {', '.join(open_stages) or 'none'}",
             f"waiting for approval: {len(proposed)}" + ("".join(f"\n  - {p}" for p in proposed))]
    order = {"error": 0, "warning": 1, "note": 2}
    errors = sum(1 for i in issues if i.level == "error")
    warnings = sum(1 for i in issues if i.level == "warning")
    lines.append(f"{errors} errors, {warnings} warnings")
    shown = [i for i in issues if verbose or i.level != "note"]
    lines += [f"  {i}" for i in sorted(shown, key=lambda i: (order[i.level], i.entry))]
    renamed = sum(1 for i in issues if i.level == "note" and "renamed to" in i.message)
    snapshots = sum(1 for i in issues if i.level == "note" and i.message.startswith("snapshot cites"))
    if (renamed or snapshots) and not verbose:
        parts = ([f"{renamed} affects paths followed through git renames (bitabu log list shows them)"]
                 if renamed else []) + \
                ([f"{snapshots} citations in closed stage snapshots of entries superseded since, as expected"] if snapshots else [])
        lines.append("nothing to fix: " + "; ".join(parts) + " (list them with --verbose)")
    return "\n".join(lines)
