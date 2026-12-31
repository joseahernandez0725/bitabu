"""Open and close stages; draft the stage document from the log and git.

Closing takes two passes of the same command, so the person always reviews:
1. `bitabu stage close` writes a draft of the stage document (what the log and git
   know) and stops;
2. the person adds what only they know, then runs it again: the document is checked
   and the closing entry is written. A stage with proposed entries does not close.
"""
from __future__ import annotations

import re
import subprocess
from dataclasses import dataclass, field
from pathlib import Path

from . import coord, owners, worklog, writer

STAGES_DOCS = "docs/stages"
# an entry id, not a dated file name inside a path ("docs/measurements/2026-12-01-sample.md")
ID_IN_TEXT = re.compile(r"(?<![/\w-])\d{4}-\d{2}-\d{2}-[a-z0-9][a-z0-9\-]*[a-z0-9](?![\w-]|\.\w)")
PATH_IN_TEXT = re.compile(r"`([\w.\-]+(?:/[\w.\-]+)+)`")
DRAFT_MARK = "<!-- draft:"
EMPTY_TREE = "4b825dc642cb6eb9a060e54bf8d69288fbee4904"   # git's empty tree: the base when the opening is the first commit
TITLE_MAX = 60


def git(repo: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True,
                          encoding="utf-8", errors="replace").stdout


def stage_entries(wl: worklog.Worklog, stage: str) -> list[worklog.Entry]:
    return [e for e in wl.entries.values() if e.stage == stage]


def opening(wl: worklog.Worklog, stage: str) -> worklog.Entry | None:
    opens = [e for e in stage_entries(wl, stage) if e.type == "stage" and e.status == "open"]
    return min(opens, key=lambda e: e.id) if opens else None


def doc_path(repo: Path, stage: str) -> Path | None:
    hits = sorted((repo / STAGES_DOCS).glob(f"{stage}-*.md")) + sorted((repo / STAGES_DOCS).glob(f"{stage}.md"))
    return hits[0] if hits else None


def stages_on_branches(repo: Path) -> dict[str, str]:
    """Stages with an entry on any branch git knows here: name -> a branch that has it. Nothing is fetched."""
    found: dict[str, str] = {}
    for path, branch in worklog.branch_files(repo, f"{worklog.WORKLOG_DIR}/stages").items():
        m = worklog.STAGE_ID.match(Path(path).stem)
        if m:
            found.setdefault(m.group(2).upper().replace("-", "_"), branch)
    return found


def next_free(repo: Path, used: set[str]) -> str:
    return owners.next_stage(repo, {int(m.group()) for m in (re.search(r"\d{2}", s) for s in used) if m})


def goal_of(op: worklog.Entry) -> str:
    return op.title.split(":", 1)[-1].strip()


# --------------------------------------------------------------------------- open
def open_stage(repo: Path, stage: str, goal: str, today: str | None = None,
               routes: list[str] | None = None) -> writer.Written:
    """`routes`: files or folders the stage will touch. They count as in scope for this machine's chats, also when
    no spec task covers the work."""
    repo = repo.resolve()
    if not worklog.STAGE_NAME.match(stage):
        raise writer.LogError(f"'{stage}' is not STAGE_<NN>[letter], e.g. STAGE_04 or STAGE_04A")
    wl = worklog.load(repo)
    if stage in wl.closed_stages():
        raise writer.LogError(f"{stage} is already closed; open the next one")
    if opening(wl, stage):
        raise writer.LogError(f"{stage} is already open")
    still = next((e.stage for e in writer.open_stages(wl) if e.machine == writer.machine_name()), "")
    if still:                                # another machine's open stage is its own business
        raise writer.LogError(f"{still} is still open; close it first (bitabu stage close {still})")
    elsewhere = stages_on_branches(repo)
    refusal = f"{stage} is already used on {elsewhere[stage]}" if stage in elsewhere else \
        owners.stage_refusal(repo, stage)
    if refusal:
        raise writer.LogError(f"{refusal}; the next free number is "
                              f"{next_free(repo, set(elsewhere) | {e.stage for e in wl.entries.values()})}")
    goal = " ".join(goal.split())
    if not goal:
        raise writer.LogError("say in one line what the stage is for")
    date = today or writer.today_utc()
    slug = writer.slugify(goal, words=4)
    paths = [p for p in (coord.claim_path(repo, r) for r in routes or []) if p]
    entry_id = f"{date}-{writer.machine_name()}-{stage.lower().replace('_', '-')}-{slug}"
    rel = f"{worklog.WORKLOG_DIR}/stages/{entry_id}.md"
    if (repo / rel).exists():
        raise writer.LogError(f"{rel} already exists")
    (repo / rel).parent.mkdir(parents=True, exist_ok=True)
    with open(repo / rel, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(writer.render("stage", entry_id, "open", stage, [], "",
                               f"{stage} opened on {date}: {goal}" + (f"\nRoutes: {', '.join(paths)}" if paths else "")))
    return writer.Written(entry_id, rel, stage, [])


# --------------------------------------------------------------------------- git facts
@dataclass
class GitFacts:
    since: str = ""                                   # commit that opened the stage
    commits: list[tuple[str, str]] = field(default_factory=list)   # (sha, subject), oldest first
    files: list[str] = field(default_factory=list)
    uncommitted: int = 0


def git_facts(repo: Path, open_entry: worklog.Entry) -> GitFacts:
    facts = GitFacts()
    added = git(repo, "log", "--diff-filter=A", "--format=%H", "--", open_entry.path).split()
    if added:
        facts.since = added[-1]
        log = git(repo, "log", "--reverse", "--no-merges", "--format=%H%x1f%s", f"{facts.since}..HEAD")
        facts.commits = [tuple(l.split("\x1f", 1)) for l in log.splitlines() if "\x1f" in l]
        base = facts.since
        # the opening may share its commit with the stage's first work: then that commit is the stage's too
        own = [p for p in git(repo, "show", "--name-only", "--format=", facts.since).splitlines() if p.strip()]
        if any(p != open_entry.path for p in own):
            facts.commits.insert(0, (facts.since, git(repo, "log", "-1", "--format=%s", facts.since).strip()))
            base = git(repo, "rev-parse", "--verify", "--quiet", facts.since + "^").strip() or EMPTY_TREE
        names = git(repo, "diff", "--name-only", "--diff-filter=d", base, "HEAD")  # not deleted
        facts.files = sorted(p for p in names.splitlines() if p and not p.startswith(worklog.WORKLOG_DIR + "/"))
    facts.uncommitted = len([l for l in git(repo, "status", "--porcelain").splitlines() if l.strip()])
    return facts


# --------------------------------------------------------------------------- draft
def stage_title(goal: str) -> str:
    """The goal as the person wrote it (a goal may start with a command name, so no capital is added); a long one is
    cut where a clause ends (": " or ", "), or else between words."""
    title = goal.split(";")[0].strip() or "stage"
    if len(title) <= TITLE_MAX:
        return title
    head = title[:TITLE_MAX]
    cut = max(head.rfind(": "), head.rfind(", "))
    return head[:cut] if cut >= 15 else head.rsplit(" ", 1)[0].rstrip(",:") + " …"


def draft(repo: Path, wl: worklog.Worklog, stage: str, today: str) -> str:
    op = opening(wl, stage)
    goal = goal_of(op) if op else ""
    entries = stage_entries(wl, stage)
    in_force = [e for e in entries if e.type in ("decision", "pitfall") and wl.current(e.id)]
    replaced = [e for e in entries if e.supersedes and e.supersedes in wl.entries]
    handovers = [e for e in entries if e.type == "handover"]
    facts = git_facts(repo, op) if op else GitFacts()

    out = [f"# {stage} — {stage_title(goal)}", "",
           f"Closed {today} · machine `{writer.machine_name()}`.",
           "This document is a snapshot and is not edited after closing. What is true today lives in `.worklog/`.",
           "", f"{DRAFT_MARK} written by `bitabu stage close` from the log and git. Fill in the paragraph, add what "
           "only you know, delete this line, then run `bitabu stage close` again. -->", "",
           "## What was done", "", f"Goal when it opened: {goal}", "",
           "_One paragraph: what was built or learned, and why it matters._", ""]
    for kind, title in (("decision", "Decisions"), ("pitfall", "Pitfalls")):
        rows = [e for e in in_force if e.type == kind]
        if rows:
            out += [f"## {title}", ""]
            out += [f"- `{e.id}` — {e.title}" for e in sorted(rows, key=lambda e: e.id)]
            out.append("")
    if replaced:
        out += ["## Changed during the stage", ""]
        out += [f"- `{e.id}` supersedes `{e.supersedes}`" for e in sorted(replaced, key=lambda e: e.id)]
        out.append("")
    if handovers:
        out += ["## Hand-overs", ""]
        for h in sorted(handovers, key=lambda e: e.id):
            out.append(f"- `{h.id}`")
            out += [f"  {line}" for line in h.body.splitlines() if line.strip()]
        out.append("")
    out += ["## Carried to the next stage", "", "_What is left, and what the next stage starts with._", ""]
    if facts.files:
        out += [f"## Files ({len(facts.files)})", ""]
        out += [f"- `{p}`" for p in facts.files[:40]]
        if len(facts.files) > 40:
            out.append(f"- … {len(facts.files) - 40} more")
        out.append("")
    out += ["## Commits", ""]
    if facts.commits:
        out += [f"- `{sha[:7]}` {subject}" for sha, subject in facts.commits]
    else:
        out.append("- none since the stage opened")
    if facts.uncommitted:
        out.append(f"- plus {facts.uncommitted} uncommitted changes, to commit together with the closing entry")
    out.append("")
    return "\n".join(out)


def stage_folders(repo: Path, wl: worklog.Worklog, stage: str) -> set[str]:
    """The folders of the files the stage touched, and the folders above them: a document may name a path from there."""
    op = opening(wl, stage)
    return {parent.as_posix() for f in (git_facts(repo, op).files if op else []) for parent in Path(f).parents
            if parent.as_posix() != "."}


def verify_doc(repo: Path, wl: worklog.Worklog, text: str, stage: str = "") -> list[str]:
    problems = []
    if DRAFT_MARK in text:
        problems.append("the document is still a draft (remove the draft line once you reviewed it)")
    if "_One paragraph:" in text or "_What is left," in text:
        problems.append("fill in the placeholders in italics")
    for entry_id in sorted(set(ID_IN_TEXT.findall(text))):
        if entry_id not in wl.entries:
            problems.append(f"cites {entry_id}, which is not in the log")
    files = worklog.tracked_files(repo, include_untracked=True)
    moves = worklog.rename_map(repo)
    missing = [p for p in sorted(set(PATH_IN_TEXT.findall(text)))
               if re.search(r"\.[A-Za-z][A-Za-z0-9]{0,6}$", p)          # not a spec key like reminders/1.2
               and p not in files and moves.get(p) not in files]
    if missing:                              # written from a folder of the stage, or still on another branch
        folders = stage_folders(repo, wl, stage)
        missing = [p for p in missing if not any(f"{d}/{p}" in files for d in folders)]
    if missing:
        elsewhere = worklog.branch_files(repo)
        problems += [f"mentions `{p}`, which does not exist" for p in missing if p not in elsewhere]
    return problems


# --------------------------------------------------------------------------- close
@dataclass
class CloseResult:
    stage: str
    doc: str
    drafted: bool                 # True: draft written, review it and run again
    entry: str = ""
    problems: list[str] = field(default_factory=list)
    opened_by: str = ""           # the machine that opened it, when it is not this one
    released: int = 0             # claims taken during the stage, let go when it closed


def close_stage(repo: Path, stage: str = "", today: str | None = None) -> CloseResult:
    repo = repo.resolve()
    wl = worklog.load(repo)
    stage = stage or writer.open_stage(wl) or ""
    if not stage:
        raise writer.LogError("no open stage to close")
    if stage in wl.closed_stages():
        raise writer.LogError(f"{stage} is already closed")
    op = opening(wl, stage)
    if not op:
        raise writer.LogError(f"{stage} was never opened")
    other = op.machine if op.machine != writer.machine_name() else ""
    proposed = sorted(e.id for e in stage_entries(wl, stage) if e.status == "proposed" and wl.current(e.id))
    if proposed:
        raise writer.LogError(f"{stage} has {len(proposed)} proposed entries; confirm or supersede them first: "
                              + ", ".join(proposed))
    errors = [str(i) for i in wl.errors]
    if errors:
        raise writer.LogError("the log has errors; run `bitabu log check`: " + "; ".join(errors[:3]))
    date = today or writer.today_utc()

    existing = doc_path(repo, stage)
    if existing is None:
        slug = op.id.split(stage.lower().replace("_", "-") + "-", 1)[-1]
        target = repo / STAGES_DOCS / f"{stage}-{slug}.md"
        target.parent.mkdir(parents=True, exist_ok=True)
        with open(target, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(draft(repo, wl, stage, date))
        return CloseResult(stage, target.relative_to(repo).as_posix(), drafted=True, opened_by=other)

    rel = existing.relative_to(repo).as_posix()
    problems = verify_doc(repo, wl, existing.read_text(encoding="utf-8"), stage)
    if problems:
        return CloseResult(stage, rel, drafted=False, problems=problems, opened_by=other)
    entry_id = f"{date}-{writer.machine_name()}-{stage.lower().replace('_', '-')}-closed"
    path = f"{worklog.WORKLOG_DIR}/stages/{entry_id}.md"
    with open(repo / path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(writer.render("stage", entry_id, "closed", stage, [rel], op.id,
                               f"{stage} closed on {date}.\nSnapshot: {rel}"))
    return CloseResult(stage, rel, drafted=False, entry=entry_id, opened_by=other,
                       released=coord.release_stage(repo, stage))


def commit_close(repo: Path, result: CloseResult) -> tuple[str, int]:
    """Commit what closing the stage wrote: its document and its log entries, nothing else. Returns the commit and how
    many other changes are still uncommitted."""
    repo = repo.resolve()
    wl = worklog.load(repo)
    paths = [result.doc] + sorted(e.path for e in stage_entries(wl, result.stage))
    goal = goal_of(opening(wl, result.stage))
    for args in (["add", "--", *paths],
                 ["commit", "-q", "-m", f"Close {result.stage} with bitabu stage close: {goal}", "--", *paths]):
        p = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True,
                           encoding="utf-8", errors="replace")
        if p.returncode != 0:
            raise writer.LogError(f"{result.stage} is closed, but git did not commit it: "
                                  + ((p.stderr or p.stdout).strip() or f"git {args[0]} failed"))
    left = [l for l in git(repo, "status", "--porcelain").splitlines() if l.strip()]
    return git(repo, "rev-parse", "--short", "HEAD").strip(), len(left)


def last_closed(repo: Path, wl: worklog.Worklog) -> str:
    """The stage closed last: by the closing entry's date, then by when git took it in (not yet committed = newest).
    Not by name: stages are not always closed in name order (STAGE_05J after STAGE_07)."""
    closings = [e for e in wl.entries.values() if e.type == "stage" and e.status == "closed"]
    if not closings:
        return ""
    def when(e: worklog.Entry) -> tuple[str, int]:
        added = git(repo, "log", "--diff-filter=A", "--format=%ct", "--", e.path).split()
        return e.id[:10], int(added[-1]) if added else 2 ** 62
    return max(closings, key=when).stage


def status(repo: Path) -> str:
    wl = worklog.load(repo.resolve())
    stage = writer.open_stage(wl)
    if not stage:
        last = last_closed(repo.resolve(), wl)
        return "No open stage." + (f" Last closed: {last}." if last else "") + \
            " Open one with: bitabu stage open STAGE_<NN>[letter] \"goal\""
    entries = stage_entries(wl, stage)
    count = lambda t: sum(1 for e in entries if e.type == t and wl.current(e.id))  # noqa: E731
    proposed = [e.id for e in entries if e.status == "proposed" and wl.current(e.id)]
    op = opening(wl, stage)
    facts = git_facts(repo.resolve(), op) if op else GitFacts()
    lines = [f"Open: {stage} — {goal_of(op) if op else ''}",
             f"  {count('decision')} decisions, {count('pitfall')} pitfalls, {count('handover')} hand-overs; "
             f"{len(facts.commits)} commits, {len(facts.files)} files since it opened",
             f"  waiting for approval: {len(proposed)}"]
    lines += [f"    - {p}" for p in proposed]
    lines += [f"  also open: {e.stage}, on {e.machine or 'another machine'}" for e in writer.open_stages(wl)
              if e.stage != stage]
    lines.append("  ready to close" if not proposed else "  not ready to close: confirm or supersede the proposed entries")
    return "\n".join(lines)
