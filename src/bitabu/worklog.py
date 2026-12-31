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
    about: str = ""                # the closed stage it is about, when it was recorded after that stage closed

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
            if key in ("id", "type", "status", "stage", "supersedes", "target", "evidence", "about"):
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


ROUTES = re.compile(r"^Routes: (.+)$", re.M)


def stage_routes(wl: Worklog, machine: str) -> list[str]:
    """The files and folders this machine's open stages said they would touch (`bitabu stage open --routes`)."""
    closed = wl.closed_stages()
    return [r for e in wl.entries.values()
            if e.type == "stage" and e.status == "open" and e.stage not in closed and e.machine == machine
            for m in ROUTES.findall(e.body) for r in m.split(", ")]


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
        if e.about and e.about != e.stage:
            issues.append(Issue("error", label, f"is about {e.about}, but its stage is {e.stage}"))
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
        if e.status == "proposed" and wl.current(e.id) and e.stage in closed and not e.about:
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


# A sentence that tells the change ("no longer", "replaced") is history, not a stale instruction.
TELLS_THE_CHANGE = re.compile(r"\b(supersede[sd]?|replace[sd]?|instead of|no longer|formerly|previously|used to|"
                              r"until|was|were|before|ya no|antes|reemplaz\w+|en lugar de|en vez de)\b", re.I)
WHY = re.compile(r"^\W*(why|por qué|porque)\b.*", re.I | re.M | re.S)
SAME_WORDS = 0.6                 # share of the replaced decision's words a sentence must have
LEAST_WORDS = 4


def _words(text: str) -> set[str]:
    from .writer import STOP
    words = {w for w in re.findall(r"\w{3,}", text.lower()) if w not in STOP}
    return {w[:-1] if w.endswith("s") and len(w) > 4 else w for w in words}


def _sentences(text: str) -> list[tuple[int, str]]:
    """(line where it starts, sentence) for each sentence of a Markdown text, wrapped lines joined; code blocks and
    headings are left out."""
    out: list[tuple[int, str]] = []
    block: list[str] = []
    start, fenced = 0, False

    def flush() -> None:
        joined = "\n".join(block)
        at = 0
        for m in re.finditer(r"[.;:!?](?=\s)|$", joined):
            sentence = joined[at:m.end()]
            if sentence.strip():
                lead = len(sentence) - len(sentence.lstrip())
                out.append((start + joined[:at + lead].count("\n"), " ".join(sentence.split())))
            at = m.end()
        block.clear()

    for n, line in enumerate(text.splitlines(), 1):
        fence = line.lstrip().startswith(("```", "~~~"))
        if fence or fenced or not line.strip() or line.startswith("#"):
            flush()
            fenced = fenced != fence
            continue
        if re.match(r"\s*([-*+]|\d+[.)])\s|\s*\|", line):
            flush()
        if not block:
            start = n
        block.append(line)
    flush()
    return out


def contradictions(repo: Path, wl: Worklog) -> list[Issue]:
    """Notes (CLAUDE.md, AGENTS.md, READMEs, docs) with a sentence that still says what a confirmed decision replaced.

    By words, not by meaning: a sentence with most of the words of the replaced decision, among them some that the
    decision in force dropped, and none of the words it brought. A warning for a person to read."""
    by = {e.supersedes: e for e in wl.entries.values()
          if e.type == "decision" and e.status == "confirmed" and e.supersedes in wl.entries}
    pairs = []
    for old_id, new in by.items():
        while new.id in by:                  # the one in force, at the end of the chain
            new = by[new.id]
        old_words = _words(WHY.sub("", wl.entries[old_id].body))
        new_words = _words(WHY.sub("", new.body))
        if len(old_words) >= LEAST_WORDS and old_words - new_words and new_words - old_words:
            pairs.append((old_id, new.id, old_words, old_words - new_words, new_words - old_words))
    issues: list[Issue] = []
    if not pairs:
        return issues
    repo = repo.resolve()
    for p in sorted(tracked_files(repo)):
        low = "/" + p.lower()
        if not low.endswith((".md", ".mdx")) or p.startswith(WORKLOG_DIR + "/") or "/stages/" in low or "changelog" in low:
            continue
        try:
            text = (repo / p).read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        for line, sentence in _sentences(text):
            words = _words(sentence)
            if len(words) < LEAST_WORDS or TELLS_THE_CHANGE.search(sentence):
                continue
            for old_id, new_id, old_words, dropped, brought in pairs:
                shared = words & old_words
                if (len(shared) >= max(LEAST_WORDS, SAME_WORDS * len(old_words)) and words & dropped
                        and not words & brought):
                    issues.append(Issue("warning", f"{p}:{line}",
                                        f"may still say what {old_id} said, replaced by {new_id}: "
                                        f"\"{sentence if len(sentence) <= 120 else sentence[:119] + '…'}\""))
    return issues


def check(repo: Path) -> tuple[Worklog, list[Issue]]:
    wl = load(repo)
    return wl, wl.issues + citations(repo, wl) + contradictions(repo, wl)


def index_renames(db, repo: Path) -> int:
    """(:File old)-[:RENAMED_TO]->(:File new) for every rename git saw, so history survives a move."""
    prefix = repo.resolve().name
    out = subprocess.run(["git", "-C", str(repo), "log", "-M", "--reverse", "--name-status",
                          "--format=%H", "--diff-filter=R"],
                         capture_output=True, text=True, encoding="utf-8", errors="replace").stdout
    rows, sha = [], ""
    for line in out.splitlines():
        p = line.split("\t")
        if len(p) == 3:                      # same: moved with the same lines (R100), so its code did not change
            rows.append({"old": f"{prefix}/{p[1]}", "new": f"{prefix}/{p[2]}", "sha": sha, "same": p[0] == "R100"})
        elif line.strip():
            sha = line.strip()
    return db.write_rows("UNWIND $rows AS row "
                         "MERGE (o:File {path: row.old}) ON CREATE SET o.name = split(row.old, '/')[-1] "
                         "MERGE (n:File {path: row.new}) ON CREATE SET n.name = split(row.new, '/')[-1] "
                         "MERGE (o)-[r:RENAMED_TO]->(n) SET r.sha = row.sha, r.same = row.same", rows)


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
