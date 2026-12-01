"""Level 3: change what a spec says, never on its own.

The agent proposes new wording for one requirement or task, with its reason and,
when known, the commit that made the old wording untrue. The proposal is a log entry
(type `change`) that records the exact old and new text. Only a person applies it:
the `.md` changes then, and only if the old text is still there exactly as proposed.
"""
from __future__ import annotations

import datetime as _dt
import re
from dataclasses import dataclass
from pathlib import Path

from . import worklog, writer
from .specs import REQ_HEAD, TASK_LINE

KINDS = ("requirement", "task")
CRITERION_LINE = re.compile(r"^(\s*)(\d+)\.\s+")


@dataclass
class Item:
    kind: str
    key: str              # "<spec>/<number>"
    path: str             # repo-relative spec file
    start: int            # first line of the block (0-based)
    end: int              # line after the block
    block: str            # the block's lines joined with "\n"
    text: str             # the wording a change replaces by default (part of block)


def _spec_file(repo: Path, spec: str, kind: str) -> str:
    name = "requirements.md" if kind == "requirement" else "tasks.md"
    hits = sorted(p for p in worklog.tracked_files(repo, include_untracked=True)
                  if p.endswith("/" + name) and p.rsplit("/", 2)[-2] == spec)
    if not hits:
        raise writer.LogError(f"no spec '{spec}' with a {name}")
    if len(hits) > 1:
        raise writer.LogError(f"spec name '{spec}' is ambiguous: {', '.join(hits)}")
    return hits[0]


def _read(repo: Path, rel: str) -> tuple[list[str], str]:
    raw = (repo / rel).read_bytes().decode("utf-8")
    newline = "\r\n" if "\r\n" in raw else "\n"
    return raw.replace("\r\n", "\n").split("\n"), newline


def locate(repo: Path, kind: str, key: str) -> Item:
    if kind not in KINDS:
        raise writer.LogError(f"kind must be one of {', '.join(KINDS)}")
    if "/" not in key:
        raise writer.LogError("the item key is <spec>/<number>, e.g. reminders/1.2")
    spec, number = key.rsplit("/", 1)
    rel = _spec_file(repo, spec, kind)
    lines, _ = _read(repo, rel)
    if kind == "task":
        for i, line in enumerate(lines):
            m = TASK_LINE.match(line)
            if m and m.group(3) == number:
                end = i + 1
                while end < len(lines) and not TASK_LINE.match(lines[end]) and not lines[end].startswith("#"):
                    end += 1
                return Item(kind, key, rel, i, end, "\n".join(lines[i:end]), m.group(4).rstrip())
        raise writer.LogError(f"no task {number} in {rel}")

    major, _, minor = number.partition(".")
    head = None
    for i, line in enumerate(lines):
        m = REQ_HEAD.match(line)
        if m and m.group(1) == major:
            head = i
            if not minor:
                return Item(kind, key, rel, i, i + 1, line, m.group(2).strip())
            break
    if head is None:
        raise writer.LogError(f"no requirement {major} in {rel}")
    for i in range(head + 1, len(lines)):
        line = lines[i]
        if REQ_HEAD.match(line) or (line.startswith("#") and not line.startswith("####")):
            break
        c = CRITERION_LINE.match(line)
        if c and c.group(2) == minor:
            end = i + 1
            while end < len(lines) and lines[end].strip() and not CRITERION_LINE.match(lines[end]) \
                    and not lines[end].startswith("#"):
                end += 1
            block = "\n".join(lines[i:end])
            return Item(kind, key, rel, i, end, block, block[c.end():])
    raise writer.LogError(f"no acceptance criterion {number} in {rel}")


def item_text(repo: Path, kind: str, key: str) -> str:
    it = locate(repo.resolve(), kind, key)
    return (f"{it.kind} {it.key} in {it.path}, lines {it.start + 1}-{it.end}:\n{it.block}\n\n"
            f"Wording a change replaces by default:\n{it.text}")


# --------------------------------------------------------------------------- propose
def _parts(body: str) -> tuple[str, str]:
    m = re.search(r"\n--- old\n(.*)\n--- new\n(.*)$", "\n" + body, re.S)
    if not m:
        raise writer.LogError("this change has no '--- old' / '--- new' sections")
    return m.group(1), m.group(2).rstrip("\n")


def propose_change(repo: Path, kind: str, key: str, new: str, why: str, old: str = "",
                   evidence: str = "", today: str | None = None) -> writer.Written:
    repo = repo.resolve()
    if not why.strip():
        raise writer.LogError("a change needs its reason (why)")
    new = new.strip()
    if not new:
        raise writer.LogError("the new wording is empty")
    it = locate(repo, kind, key)
    old = old or it.text
    count = it.block.count(old)
    if count != 1:
        raise writer.LogError(f"the old text appears {count} times in {kind} {key}; "
                              "quote it exactly as it is now (see spec_item)")
    if old.strip() == new:
        raise writer.LogError("the new wording is the same as the old one")
    if evidence and not re.fullmatch(r"[0-9a-f]{7,40}", evidence):
        raise writer.LogError("evidence is a commit sha")
    wl = worklog.load(repo)
    stage = writer.open_stage(wl)
    if not stage:
        raise writer.LogError("no open stage: open one first")
    date = today or _dt.date.today().isoformat()
    base = f"{date}-{writer.machine_name()}-change-{writer.slugify(key.replace('/', ' '), 6)}"
    entry_id, n = base, 2
    while entry_id in wl.entries:
        entry_id, n = f"{base}-{n}", n + 1
    body = (f"Change {kind} {key}: {' '.join(new.split())[:120]}\nWhy: {' '.join(why.split())}\n\n"
            f"--- old\n{old}\n--- new\n{new}")
    lines = ["---", "type: change", f"id: {entry_id}", "status: proposed", f"stage: {stage}", "affects:",
             f"  - {it.path}", "supersedes:", f"target: {kind} {key}", f"evidence: {evidence}", "---", body, ""]
    rel = f"{worklog.WORKLOG_DIR}/changes/{entry_id}.md"
    (repo / rel).parent.mkdir(parents=True, exist_ok=True)
    with open(repo / rel, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(lines))
    return writer.Written(entry_id, rel, stage, [])


# --------------------------------------------------------------------------- apply / reject
def _change(wl: worklog.Worklog, key: str) -> worklog.Entry:
    entry_id = writer.resolve_id(wl, key)
    e = wl.entries[entry_id]
    if e.type != "change":
        raise writer.LogError(f"{entry_id} is a {e.type}, not a change")
    if e.status != "proposed":
        raise writer.LogError(f"{entry_id} is already {e.status}")
    if not wl.current(entry_id):
        raise writer.LogError(f"{entry_id} was superseded")
    return e


def _set_status(repo: Path, e: worklog.Entry, status: str) -> None:
    path = repo / e.path
    text = path.read_text(encoding="utf-8")
    new, count = re.subn(r"(?m)^status: proposed$", f"status: {status}", text, count=1)
    if count != 1:
        raise writer.LogError(f"could not find 'status: proposed' in {e.path}")
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(new)


def apply_change(repo: Path, key: str) -> tuple[str, str]:
    """The person's approval: the spec changes and the proposal becomes confirmed."""
    repo = repo.resolve()
    e = _change(worklog.load(repo), key)
    kind, item_key = e.target.split(" ", 1)
    old, new = _parts(e.body)
    it = locate(repo, kind, item_key)
    if it.block.count(old) != 1:
        raise writer.LogError(f"{kind} {item_key} changed since the proposal; the old text is not there "
                              "exactly once any more. Reject it and propose again.")
    lines, newline = _read(repo, it.path)
    block = it.block.replace(old, new, 1)
    lines[it.start:it.end] = block.split("\n")
    original = (repo / it.path).read_bytes()
    with open(repo / it.path, "w", encoding="utf-8", newline="") as fh:
        fh.write(newline.join(lines))
    try:
        _set_status(repo, e, "confirmed")
    except Exception:
        (repo / it.path).write_bytes(original)
        raise
    return e.id, it.path


def reject_change(repo: Path, key: str) -> str:
    repo = repo.resolve()
    e = _change(worklog.load(repo), key)
    _set_status(repo, e, "rejected")
    return e.id


def format_change(e: worklog.Entry) -> str:
    old, new = _parts(e.body)
    why = next((l[5:] for l in e.body.splitlines() if l.startswith("Why: ")), "")
    ev = f" (evidence: {e.evidence})" if e.evidence else ""
    return f"{e.id}\n  {e.target}{ev}\n  why: {why}\n  - {old}\n  + {new}"
