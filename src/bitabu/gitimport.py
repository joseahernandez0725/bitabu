"""Built-in git importer that writes the same graph as Relate's `git-to-graph`.

Relate's official extensions ship for macOS and Linux only. This importer
lets a Windows machine build the same graph, so Linux and Windows end up with
identical `:File`, `:Commit`, `:Person`, `:AUTHORED`, `:TOUCHED` and
`:CO_CHANGED` data. The Cypher and the rules mirror git-to-graph v0.14
(`extensions/relate-git-to-graph/src/plan.rs`):

- `git log --no-merges --relative --name-only` over the checkout;
- stored path = checkout folder name + "/" + git path, always with "/";
- paths deduplicated per commit; `files_changed` = that count;
- `CO_CHANGED` from the smaller path to the larger, counted over commits
  that touch at most `max_changeset` files (default 50).
"""
from __future__ import annotations

import subprocess
from dataclasses import dataclass, field
from itertools import combinations
from pathlib import Path

from .relate_client import Relate

WRITE_PERSONS = ("UNWIND $rows AS row MERGE (p:Person {email: row.email}) "
                 "SET p.name = row.name")
WRITE_COMMITS = ("UNWIND $rows AS row MERGE (c:Commit {sha: row.sha}) "
                 "SET c.subject = row.subject, c.authored_at = datetime(row.authored_at), "
                 "c.files_changed = row.files_changed")
WRITE_FILES = ("UNWIND $rows AS row MERGE (f:File {path: row.path}) "
               "ON CREATE SET f.name = row.name")
WRITE_AUTHORED = ("UNWIND $rows AS row MATCH (p:Person {email: row.email}) "
                  "MATCH (c:Commit {sha: row.sha}) MERGE (p)-[:AUTHORED]->(c)")
WRITE_TOUCHED = ("UNWIND $rows AS row MATCH (c:Commit {sha: row.sha}) "
                 "MATCH (f:File {path: row.path}) MERGE (c)-[:TOUCHED]->(f)")
WRITE_CO_CHANGED = ("UNWIND $rows AS row MATCH (a:File {path: row.a}) "
                    "MATCH (b:File {path: row.b}) MERGE (a)-[r:CO_CHANGED]->(b) "
                    "SET r.count = row.count")
RANGE_INDEXES = (
    "CREATE INDEX file_path IF NOT EXISTS FOR (f:File) ON (f.path)",
    "CREATE INDEX commit_sha IF NOT EXISTS FOR (c:Commit) ON (c.sha)",
    "CREATE INDEX person_email IF NOT EXISTS FOR (p:Person) ON (p.email)",
)
INDEX_COMMIT_SUBJECT = ("CREATE FULLTEXT INDEX commit_subject IF NOT EXISTS "
                        "FOR (c:Commit) ON EACH [c.subject]")

RS, US = "\x1e", "\x1f"


@dataclass
class GitCommit:
    sha: str
    name: str
    email: str
    authored_at: str
    subject: str
    paths: list[str] = field(default_factory=list)  # stored paths, deduped, git order


def stored_path(prefix: str, git_path: str) -> str:
    return f"{prefix}/{git_path}"


def read_history(repo: Path) -> list[GitCommit]:
    """Newest first, like `git log`."""
    out = subprocess.run(
        ["git", "-C", str(repo), "--no-pager", "log", "--no-merges", "--no-color",
         "--no-ext-diff", "--no-textconv", "--relative", "--name-only",
         f"--format={RS}%H{US}%aN{US}%aE{US}%aI{US}%s", "--", "."],
        capture_output=True, check=True, text=True, encoding="utf-8", errors="replace",
    ).stdout
    prefix = repo.resolve().name
    commits = []
    for block in out.split(RS)[1:]:
        head, _, body = block.partition("\n")
        sha, name, email, authored_at, subject = head.split(US, 4)
        seen: dict[str, None] = {}
        for line in body.splitlines():
            line = line.strip()
            if line:
                seen.setdefault(stored_path(prefix, line), None)
        commits.append(GitCommit(sha, name, email, authored_at, subject, list(seen)))
    return commits


def import_history(db: Relate, repo: Path, max_changeset: int = 50) -> dict:
    commits = read_history(repo)
    people: dict[str, tuple[str, str]] = {}  # email -> (authored_at, name) of newest commit
    files: set[str] = set()
    pairs: dict[tuple[str, str], int] = {}
    for c in commits:
        prev = people.get(c.email)
        if prev is None or c.authored_at > prev[0]:
            people[c.email] = (c.authored_at, c.name)
        files.update(c.paths)
        if len(c.paths) <= max_changeset:
            for a, b in combinations(sorted(c.paths), 2):
                pairs[(a, b)] = pairs.get((a, b), 0) + 1

    for stmt in RANGE_INDEXES:
        db.write(stmt)
    db.write_rows(WRITE_PERSONS, ({"email": e, "name": n} for e, (_, n) in sorted(people.items())))
    db.write_rows(WRITE_COMMITS, ({"sha": c.sha, "subject": c.subject, "authored_at": c.authored_at,
                                   "files_changed": len(c.paths)} for c in commits))
    db.write_rows(WRITE_FILES, ({"path": p, "name": p.rsplit("/", 1)[-1]} for p in sorted(files)))
    db.write_rows(WRITE_AUTHORED, ({"email": c.email, "sha": c.sha} for c in commits))
    touched = db.write_rows(WRITE_TOUCHED, ({"sha": c.sha, "path": p} for c in commits for p in c.paths))
    db.write_rows(WRITE_CO_CHANGED, ({"a": a, "b": b, "count": n} for (a, b), n in sorted(pairs.items())))
    db.write(INDEX_COMMIT_SUBJECT)
    return {"commits": len(commits), "people": len(people), "files": len(files),
            "touched": touched, "co_changed": len(pairs)}
