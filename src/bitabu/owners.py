"""`.bitabu-owners` (committed): which machine a task, a folder or a range of stage numbers belongs to.

One rule per line, `<what> <machine>`; as in CODEOWNERS, the last rule that matches wins:

    specs/          windows      # a folder: its tasks are ticked there
    checkout/2      linux        # a spec task, with its subtasks
    checkout/*      windows
    STAGE_20-39     linux        # stage numbers `stage open` lets each machine use

It changes what BitaBu says and which stage numbers it gives; it stops no edit.
"""
from __future__ import annotations

import re
from fnmatch import fnmatchcase
from pathlib import Path

from . import writer

FILE = ".bitabu-owners"
RANGE = re.compile(r"^STAGE_(\d{2})-(?:STAGE_)?(\d{2})$")


def load(repo: Path) -> list[tuple[str, str]]:
    try:
        lines = (repo / FILE).read_text(encoding="utf-8").splitlines()
    except FileNotFoundError:
        return []
    rows = [line.split("#", 1)[0].split() for line in lines]
    return [(r[0], re.sub(r"[^a-z0-9]+", "-", r[1].lower()).strip("-")) for r in rows if len(r) == 2]


def _matches(pattern: str, name: str) -> bool:
    if pattern.endswith("/"):
        return name.startswith(pattern)
    return fnmatchcase(name, pattern) or name.startswith((pattern + "/", pattern + "."))


def owner(repo: Path, *names: str) -> str:
    """The machine that owns any of these names (a task key, its tasks.md); "" when no rule says."""
    found = [who for pattern, who in load(repo) if not RANGE.match(pattern) and any(_matches(pattern, n) for n in names)]
    return found[-1] if found else ""


def other_owner(repo: Path, *names: str) -> str:
    """The owner when it is another machine, else ""."""
    who = owner(repo, *names)
    return "" if who == writer.machine_name() else who


def stage_ranges(repo: Path) -> list[tuple[int, int, str]]:
    return [(int(m.group(1)), int(m.group(2)), who) for pattern, who in load(repo) if (m := RANGE.match(pattern))]


def stage_refusal(repo: Path, stage: str) -> str:
    """Why this machine may not open that number; "" when it may."""
    number, me = int(re.search(r"\d{2}", stage).group()), writer.machine_name()
    ranges = stage_ranges(repo)
    mine = [(a, b) for a, b, who in ranges if who == me]
    if any(a <= number <= b for a, b in mine):
        return ""
    theirs = next((who for a, b, who in ranges if a <= number <= b), "")
    if theirs:
        return f"{stage} is in the range of {theirs} ({FILE})"
    if mine:
        return f"{stage} is outside this machine's range, " + ", ".join(f"STAGE_{a:02d}-{b:02d}" for a, b in mine) + f" ({FILE})"
    return ""


def next_stage(repo: Path, used: set[int]) -> str:
    """The next number this machine may open: after its last used one in its own range, or after every number used."""
    ranges, me = stage_ranges(repo), writer.machine_name()
    mine = [(a, b) for a, b, who in ranges if who == me]
    for a, b in mine:
        n = max((u for u in used if a <= u <= b), default=a - 1) + 1
        if n <= b:
            return f"STAGE_{n:02d}"
    if mine:
        return f"none left in this machine's range ({FILE})"
    n = max(used, default=0) + 1
    while any(a <= n <= b for a, b, _ in ranges):
        n += 1
    return f"STAGE_{n:02d}"
