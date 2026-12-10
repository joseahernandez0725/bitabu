"""Stale tasks judged by their own lines, written by `bitabu build` with git blame (git is all it needs).

For each task-file pair that `stale_tasks` reports, the task's own lines are the lines of the file, as it was when the
task was ticked, written from the commit that created the task's lines in tasks.md up to the one that ticked it (rule B,
chosen by measuring both rules on the demo and on ContentBu). `git blame --reverse` from the ticking commit to HEAD then
says which of those lines changed or disappeared later. Spacing (`-w`) and lines moved inside the file (`-M`) do not
count. The result goes on the `IMPLEMENTED_IN` relationship:

- `own_lines`: how many lines are the task's own;
- `own_changed`: how many of them changed later;
- `other_changed`: how many other lines of that file changed, went away or were written later (`git blame` at HEAD
  finds the lines added since, which a reverse blame cannot see).

Each blame runs once per file and commit in a build, and only for the pairs that are stale.
"""
from __future__ import annotations

import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from . import queries


def _git(repo: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True,
                          encoding="utf-8", errors="replace").stdout


def _porcelain(out: str) -> list[tuple[str, int, int]]:
    """(sha, line in the source revision, line in the final revision) for each line of blame --porcelain."""
    rows = []
    for line in out.splitlines():
        parts = line.split(" ")
        if len(parts) >= 3 and len(parts[0]) == 40 and parts[1].isdigit() and parts[2].isdigit():
            rows.append((parts[0], int(parts[1]), int(parts[2])))
    return rows


class Blamer:
    def __init__(self, repo: Path):
        self.repo = repo
        self.head = _git(repo, "rev-parse", "HEAD").strip()
        self._at: dict[tuple[str, str], list[tuple[str, int, int]]] = {}
        self._later: dict[tuple[str, str], set[int]] = {}
        self._range: dict[tuple[str, str], set[str]] = {}
        self._added: dict[tuple[str, str], int] = {}

    def at(self, rev: str, path: str) -> list[tuple[str, int, int]]:
        """Who wrote each line of the file at rev."""
        key = (rev, path)
        if key not in self._at:
            self._at[key] = _porcelain(_git(self.repo, "blame", "-w", "-M", "--porcelain", rev, "--", path))
        return self._at[key]

    def changed_after(self, rev: str, path: str) -> set[int]:
        """Lines of the file at rev (by their number there) that changed or went away between rev and HEAD."""
        key = (rev, path)
        if key not in self._later:
            out = _git(self.repo, "blame", "-w", "-M", "--porcelain", "--reverse", f"{rev}..{self.head}", "--", path)
            # with --reverse, each line names the last commit it survived to, and its number at rev comes second
            self._later[key] = {src for sha, src, _ in _porcelain(out) if sha != self.head}
        return self._later[key]

    def written_after(self, rev: str, path: str) -> int:
        """Lines of the file at HEAD written by commits after rev: what was added or rewritten since."""
        key = (rev, path)
        if key not in self._added:
            since = set(_git(self.repo, "rev-list", f"{rev}..{self.head}").split())
            self._added[key] = sum(1 for sha, _, _ in self.at(self.head, path) if sha in since)
        return self._added[key]

    def commits_between(self, first: str, last: str) -> set[str]:
        """first and last and every commit between them."""
        key = (first, last)
        if key not in self._range:
            has_parent = bool(_git(self.repo, "rev-parse", "-q", "--verify", first + "^").strip())
            spec = [f"{first}^..{last}"] if has_parent else [last]
            self._range[key] = set(_git(self.repo, "rev-list", *spec).split())
        return self._range[key]


def index_own_lines(db, repo: Path) -> dict:
    """Write own_lines, own_changed and other_changed on each stale IMPLEMENTED_IN; after the specs are indexed."""
    repo = repo.resolve()
    blamer = Blamer(repo)
    created = {r["task"]: r["sha"] for r in db.read(
        "MATCH (c:Commit)-[:REVISITED]->(t:Task) WITH t, c ORDER BY c.authored_at "
        "WITH t, collect(c.sha)[0] AS sha RETURN t.key AS task, sha")}
    stale = queries.stale_tasks(db)
    # git blame is the slow part: run each (commit, file) once, several at a time (each is its own git process)
    jobs = {(t["done_in"]["sha"], f["file"].split("/", 1)[1]) for t in stale for f in t["files"]}
    with ThreadPoolExecutor(max_workers=8) as pool:
        list(pool.map(lambda job: (blamer.at(*job), blamer.changed_after(*job), blamer.at(blamer.head, job[1])),
                      sorted(jobs)))
    rows = []
    for task in stale:
        done = task["done_in"]["sha"]
        mine = blamer.commits_between(created.get(task["task"], done), done)
        for f in task["files"]:
            path = f["file"].split("/", 1)[1]
            lines = blamer.at(done, path)
            if not lines:
                continue            # not in the file at that commit (renamed since): left unjudged, shown as most serious
            own = {final for sha, _, final in lines if sha in mine}
            later = blamer.changed_after(done, path)
            # other lines: those of the time it was ticked that changed since, or the lines written since, whichever
            # is more (a rewritten line counts in both; a pure addition or a pure deletion only in one)
            other = max(len(later - own), blamer.written_after(done, path) if not own & later else 0)
            rows.append({"task": task["task"], "file": f["file"], "own": len(own),
                         "own_changed": len(own & later), "other_changed": other})
    db.write_rows("UNWIND $rows AS row MATCH (t:Task {key: row.task})-[r:IMPLEMENTED_IN]->(f:File {path: row.file}) "
                  "SET r.own_lines = row.own, r.own_changed = row.own_changed, r.other_changed = row.other_changed",
                  rows)
    return {"pairs_judged": len(rows),
            "own_lines_changed": sum(1 for r in rows if r["own_changed"]),
            "other_parts_only": sum(1 for r in rows if not r["own_changed"] and r["other_changed"])}
