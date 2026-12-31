"""Write to the log without ever editing an entry.

- propose: the agent (or a person) adds a new entry, always born `proposed`.
- supersede: a proposal with `supersedes: <id>`; the old entry stays as it was.
- confirm: the one change a person makes to an existing entry, proposed -> confirmed.

The code fills in what it knows (id, date, machine, stage, folder) and checks the
rest (paths, links) before anything is written. Agents get propose; only a person
confirms, so there is no confirm tool over MCP.
"""
from __future__ import annotations

import datetime as _dt
import os
import re
import socket
from dataclasses import dataclass
from pathlib import Path

from . import worklog

PROPOSABLE = ("decision", "pitfall", "handover")
STOP = {"a", "an", "the", "of", "to", "in", "on", "for", "and", "or", "is", "are", "be", "by", "with",
        "it", "its", "this", "that", "we", "our", "use", "uses", "el", "la", "los", "las", "de", "del",
        "en", "y", "o", "un", "una", "que", "se", "por", "para", "con"}


class LogError(ValueError):
    pass


def machine_name() -> str:
    raw = os.environ.get("BITABU_MACHINE") or socket.gethostname()
    slug = re.sub(r"[^a-z0-9]+", "-", raw.lower()).strip("-")
    return slug or "machine"


def slugify(text: str, words: int = 5) -> str:
    text = text.lower()
    for a, b in (("á", "a"), ("é", "e"), ("í", "i"), ("ó", "o"), ("ú", "u"), ("ñ", "n"), ("ü", "u")):
        text = text.replace(a, b)
    tokens = [t for t in re.findall(r"[a-z0-9]+", text) if t not in STOP]
    return "-".join(tokens[:words]) or "entry"


def normalize_path(path: str) -> str:
    path = path.strip().replace("\\", "/")
    while path.startswith("./"):
        path = path[2:]
    return path.lstrip("/")


def today_utc() -> str:
    """Today in UTC: machines in different time zones date the same moment alike."""
    return _dt.datetime.now(_dt.timezone.utc).date().isoformat()


def open_stages(wl: worklog.Worklog) -> list[worklog.Entry]:
    """The opening entries of the stages not closed yet, oldest first (each machine may have one)."""
    closed = wl.closed_stages()
    return sorted((e for e in wl.entries.values()
                   if e.type == "stage" and e.status == "open" and e.stage not in closed),
                  key=lambda e: (e.date, e.stage))


def open_stage(wl: worklog.Worklog) -> str | None:
    """The stage this machine has open; without one, the most recent that another machine has open."""
    opened = open_stages(wl)
    mine = [e for e in opened if e.machine == machine_name()]
    return (mine or opened)[-1].stage if opened else None


@dataclass
class Written:
    id: str
    path: str
    stage: str
    notes: list[str]


def render(type_: str, entry_id: str, status: str, stage: str, affects: list[str],
           supersedes: str, body: str, about: str = "") -> str:
    lines = ["---", f"type: {type_}", f"id: {entry_id}", f"status: {status}", f"stage: {stage}"]
    lines += ([f"about: {about}"] if about else []) + ["affects:"]
    lines += [f"  - {a}" for a in affects]
    lines += [f"supersedes: {supersedes}", "---", body.strip(), ""]
    return "\n".join(lines)


def propose(repo: Path, type_: str, text: str, why: str = "", affects: list[str] | None = None,
            supersedes: str = "", topic: str = "", stage: str = "", today: str | None = None,
            about: str = "") -> Written:
    """`about`: a closed stage. The entry belongs to it, without opening another stage; its document stays as it was."""
    repo = repo.resolve()
    if type_ not in PROPOSABLE:
        raise LogError(f"type must be one of {', '.join(PROPOSABLE)} (stages are opened and closed by a person)")
    text = " ".join(text.split())
    if not text:
        raise LogError("the entry needs a text")
    if type_ == "decision" and not why.strip():
        raise LogError("a decision needs its reason (why)")
    wl = worklog.load(repo)
    notes: list[str] = []

    if about and about not in wl.closed_stages():
        raise LogError(f"{about} is not a closed stage; an entry of an open stage needs no `about`")
    stage = about or stage or open_stage(wl) or ""
    if not stage:
        raise LogError("no open stage: open one first, or say which closed stage it is about (--about STAGE_<NN>)")
    if not worklog.STAGE_NAME.match(stage):
        raise LogError(f"stage '{stage}' is not STAGE_<NN>[letter]")
    if stage in wl.closed_stages() and not about:
        raise LogError(f"{stage} is closed; propose it in the open stage, or with --about {stage}")

    files = worklog.tracked_files(repo, include_untracked=True)
    moves = worklog.rename_map(repo)
    clean: list[str] = []
    for a in affects or []:
        a = normalize_path(a)
        if not a:
            continue
        if a in files:
            clean.append(a)
        elif a in moves and moves[a] in files:
            clean.append(moves[a])
            notes.append(f"{a} was renamed; recorded as {moves[a]}")
        else:
            raise LogError(f"affects {a}, which does not exist in the repository")

    if supersedes:
        if supersedes not in wl.entries:
            raise LogError(f"supersedes {supersedes}, which does not exist")
        if not wl.current(supersedes):
            raise LogError(f"{supersedes} was already superseded; supersede the entry in force instead")
        old = wl.entries[supersedes]
        if old.type != type_:
            raise LogError(f"a {type_} cannot supersede a {old.type}")

    date = today or today_utc()
    base = f"{date}-{machine_name()}-{slugify(topic or text)}"
    entry_id, n = base, 2
    while entry_id in wl.entries or (repo / worklog.WORKLOG_DIR / worklog.TYPES[type_] / f"{entry_id}.md").exists():
        entry_id, n = f"{base}-{n}", n + 1

    body = text + (f"\nWhy: {' '.join(why.split())}" if why.strip() else "")
    rel = f"{worklog.WORKLOG_DIR}/{worklog.TYPES[type_]}/{entry_id}.md"
    target = repo / rel
    target.parent.mkdir(parents=True, exist_ok=True)
    with open(target, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(render(type_, entry_id, "proposed", stage, clean, supersedes, body, about))

    problems = [i for i in worklog.load(repo).issues if i.entry == entry_id and i.level == "error"]
    if problems:  # should not happen; never leave a broken entry behind
        target.unlink()
        raise LogError("; ".join(i.message for i in problems))
    return Written(entry_id, rel, stage, notes)


def pending(repo: Path) -> list[worklog.Entry]:
    wl = worklog.load(repo)
    return sorted((e for e in wl.entries.values() if e.status == "proposed" and wl.current(e.id)),
                  key=lambda e: e.id)


def resolve_id(wl: worklog.Worklog, key: str) -> str:
    """Accept a full id or a unique ending (the topic)."""
    if key in wl.entries:
        return key
    hits = [i for i in wl.entries if i.endswith("-" + key)]
    if len(hits) == 1:
        return hits[0]
    raise LogError(f"no entry '{key}'" if not hits else f"'{key}' matches {len(hits)} entries: {', '.join(hits)}")


def confirm(repo: Path, key: str) -> str:
    """proposed -> confirmed: the person's approval, the only edit an entry ever gets."""
    repo = repo.resolve()
    wl = worklog.load(repo)
    entry_id = resolve_id(wl, key)
    e = wl.entries[entry_id]
    if e.type == "stage":
        raise LogError("stages are opened and closed, not confirmed")
    if e.type == "change":
        raise LogError("a spec change is approved with `bitabu spec apply` (it edits the spec), "
                       "or turned down with `bitabu spec reject`")
    if e.status != "proposed":
        raise LogError(f"{entry_id} is already {e.status}")
    if not wl.current(entry_id):
        raise LogError(f"{entry_id} was superseded; confirm the entry that replaced it")
    path = repo / e.path
    text = path.read_text(encoding="utf-8")
    new, count = re.subn(r"(?m)^status: proposed$", "status: confirmed", text, count=1)
    if count != 1:
        raise LogError(f"could not find 'status: proposed' in {e.path}")
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(new)
    return entry_id
