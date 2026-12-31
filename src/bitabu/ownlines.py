"""Stale tasks judged by their own lines, written by `bitabu build` with git blame (git is all it needs).

For each task-file pair that `stale_tasks` reports, the task's own lines are the lines of the file, as it was when the
task was ticked, written from the commit that created the task's lines in tasks.md up to the one that ticked it (rule B,
chosen by measuring both rules on the demo and on ContentBu). `git blame --reverse` from the ticking commit to HEAD then
says which of those lines changed or disappeared later. Spacing (`-w`), lines moved inside the file (`-M`), comments and
statements split over other lines (noise.py) do not count. A file renamed since is followed under its new name. The result goes on the `IMPLEMENTED_IN` relationship:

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

from . import noise, queries, worklog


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
        self._noise: dict[tuple[str, str], tuple[set[int], set[int]]] = {}
        self.moves = worklog.rename_map(repo)
        self._exists: dict[tuple[str, str], bool] = {}

    def exists(self, rev: str, path: str) -> bool:
        key = (rev, path)
        if key not in self._exists:
            self._exists[key] = bool(_git(self.repo, "ls-tree", "--name-only", rev, "--", path).strip())
        return self._exists[key]

    def name_at(self, rev: str, path: str) -> str:
        """The name the file had at rev: `path`, or the one it was renamed from or to; "" when it was not there."""
        if self.exists(rev, path):
            return path
        now = self.moves.get(path, path)
        names = [now] + [old for old, new in self.moves.items() if new == now]
        return next((n for n in names if self.exists(rev, n)), "")

    def at(self, rev: str, path: str) -> list[tuple[str, int, int]]:
        """Who wrote each line of the file at rev."""
        key = (rev, path)
        if key not in self._at:
            self._at[key] = _porcelain(_git(self.repo, "blame", "-w", "-M", "--porcelain", rev, "--", path))
        return self._at[key]

    def changed_after(self, rev: str, path: str) -> set[int]:
        """Lines of the file at rev (by their number there) whose code changed or went away between rev and HEAD."""
        key = (rev, path)
        now = self.name_at(self.head, path)
        if key not in self._later and now and now != path:
            # renamed: a reverse blame stops at the rename, a forward one follows it. What survived is what HEAD still
            # traces to rev; everything else at rev changed
            out = _git(self.repo, "blame", "-w", "-M", "--porcelain", f"{rev}..{self.head}", "--", now)
            kept = {src for sha, src, _ in _porcelain(out) if sha == rev}
            self._later[key] = {n for _, _, n in self.at(rev, path)} - kept - self.noise(rev, path)[0]
        if key not in self._later:
            out = _git(self.repo, "blame", "-w", "-M", "--porcelain", "--reverse", f"{rev}..{self.head}", "--", path)
            # with --reverse, each line names the last commit it survived to, and its number at rev comes second
            self._later[key] = {src for sha, src, _ in _porcelain(out) if sha != self.head}
            if self._later[key]:
                self._later[key] -= self.noise(rev, path)[0]
        return self._later[key]

    def noise(self, rev: str, path: str) -> tuple[set[int], set[int]]:
        """Lines at rev and lines at HEAD that changed without changing the code (noise.py)."""
        key = (rev, path)
        if key not in self._noise:
            now = self.name_at(self.head, path)
            if not now:
                self._noise[key] = (set(), set())
            else:
                a, b = f"{rev}:{path}", f"{self.head}:{now}"
                self._noise[key] = noise.noise(_git(self.repo, "show", a), _git(self.repo, "show", b),
                                               _git(self.repo, "diff", "-U0", "-w", "--no-color", "--no-ext-diff", a, b),
                                               path)
        return self._noise[key]

    def written_after(self, rev: str, path: str) -> int:
        """Lines of the file at HEAD written by commits after rev: what was added or rewritten since."""
        key = (rev, path)
        if key not in self._added:
            since = set(_git(self.repo, "rev-list", f"{rev}..{self.head}").split())
            now = self.name_at(self.head, path)
            lines = {n for sha, _, n in self.at(self.head, now) if sha in since} if now else set()
            self._added[key] = len(lines - self.noise(rev, path)[1]) if lines else 0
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
    jobs = {(rev, name) for rev, name in ((rev, blamer.name_at(rev, path)) for rev, path in sorted(jobs)) if name}
    with ThreadPoolExecutor(max_workers=8) as pool:
        list(pool.map(lambda job: (blamer.at(*job), blamer.changed_after(*job), blamer.written_after(*job)),
                      sorted(jobs)))
    rows = []
    for task in stale:
        done = task["done_in"]["sha"]
        mine = blamer.commits_between(created.get(task["task"], done), done)
        for f in task["files"]:
            path = blamer.name_at(done, f["file"].split("/", 1)[1])
            lines = blamer.at(done, path) if path else []
            if not lines:
                continue            # not there at that commit under any name: left unjudged, shown as most serious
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
