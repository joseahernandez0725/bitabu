"""Measure the likely files of a task that names no file yet (brief.similar_files) against a plain baseline.

    python scripts/measure_routes.py <repo> [--limit 10] [--out <file.md>] [--json <file.json>]

For each done task T with a completion commit and code routes (the brief's rule, Markdown and text left out):
- its words are taken from its text with every path and file name removed, as if it named no file yet, and
  `similar_files` is asked for `--limit` files, counting only tasks done before T's completion commit;
- the baseline is the `--limit` code files changed in the most commits before that same commit;
- each answer is scored by the share of T's routes it holds (recall) and by whether it holds at least one (hit).
With --other-specs, only done tasks of other specs count, as for the first task of a new spec: more files are asked for,
and those whose tasks all belong to T's spec are dropped before keeping `--limit`.

The graph must be built (`bitabu build`). Limits written in the report: a task's text is today's text, and so are the
mentions that make part of its routes; both could have changed after the task was ticked.
"""
from __future__ import annotations

import argparse
import json
import re
import statistics
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from bitabu import brief, queries  # noqa: E402
from bitabu.build import default_graph  # noqa: E402
from bitabu.relate_client import Relate  # noqa: E402

TASKS = """
MATCH (t:Task)-[:COMPLETED_IN]->(c:Commit) WHERE t.done
OPTIONAL MATCH (t)-[:MENTIONS]->(m:File)
OPTIONAL MATCH (t)-[r:IMPLEMENTED_IN]->(f:File) WHERE r.via_mention OR r.shared <= 3
WITH t, c, collect(DISTINCT m.path) + collect(DISTINCT f.path) AS routes
RETURN t.key AS task, t.title AS title, t.text AS text, toString(c.authored_at) AS done_at, c.sha AS sha, routes
ORDER BY done_at, task
"""

BASELINE = """
MATCH (c:Commit)-[:TOUCHED]->(f:File)
WHERE c.authored_at < datetime($before)
  AND NOT (f.path ENDS WITH '.md' OR f.path ENDS WITH '.mdx' OR f.path ENDS WITH '.txt')
WITH f, count(DISTINCT c) AS n
RETURN f.path AS file ORDER BY n DESC, file LIMIT $limit
"""

PATHLIKE = re.compile(r"`[^`]*`|\S*[/\\]\S*|\b[\w-]+\.[A-Za-z]{1,5}\b")


def code(path: str) -> bool:
    return not path.endswith((".md", ".mdx", ".txt"))


def words_without_files(title: str, text: str) -> list[str]:
    body = brief.REQS_MARK.sub("", brief.VERIFY_MARK.sub("", f"{title}\n{text or ''}"))
    return queries.search_words(PATHLIKE.sub(" ", body), 10)


def measure(repo: Path, limit: int, other_specs: bool = False) -> dict:
    graph = default_graph(repo)
    rows, skipped = [], {"no code routes": 0, "no words left": 0}
    with Relate(graph, read_only=True) as db:
        for t in db.read(TASKS):
            routes = {queries.rel(p) for p in t["routes"] if p and code(p)}
            if not routes:
                skipped["no code routes"] += 1
                continue
            words = words_without_files(t["title"], t["text"])
            if not words:
                skipped["no words left"] += 1
                continue
            spec = t["task"].rsplit("/", 1)[0]
            found = brief.similar_files(db, words, t["task"], limit * 5 if other_specs else limit, before=t["done_at"])
            if other_specs:
                found = [(f, b) for f, b in found if any(k.rsplit("/", 1)[0] != spec for k in b)]
            suggested = {f for f, _ in found[:limit]}
            baseline = {queries.rel(r["file"]) for r in db.read(BASELINE, before=t["done_at"], limit=limit)}
            rows.append({"task": t["task"], "done_at": t["done_at"], "routes": len(routes), "words": words,
                         "bitabu": len(routes & suggested) / len(routes), "baseline": len(routes & baseline) / len(routes),
                         "bitabu_hit": bool(routes & suggested), "baseline_hit": bool(routes & baseline),
                         "suggested": len(suggested)})
    head = subprocess.run(["git", "-C", str(repo), "rev-parse", "--short", "HEAD"], capture_output=True,
                          text=True).stdout.strip()
    n = len(rows)
    mean = lambda k: sum(r[k] for r in rows) / n if n else 0.0
    return {
        "repo": repo.name, "commit": head, "limit": limit, "other_specs": other_specs, "tasks": n, "skipped": skipped,
        "bitabu_recall": mean("bitabu"), "baseline_recall": mean("baseline"),
        "bitabu_hit": mean("bitabu_hit"), "baseline_hit": mean("baseline_hit"),
        "bitabu_median": statistics.median(r["bitabu"] for r in rows) if rows else 0.0,
        "baseline_median": statistics.median(r["baseline"] for r in rows) if rows else 0.0,
        "no_suggestion": sum(1 for r in rows if not r["suggested"]),
        "rows": rows,
    }


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("repo")
    p.add_argument("--limit", type=int, default=10)
    p.add_argument("--json", default="")
    p.add_argument("--other-specs", action="store_true", help="count only done tasks of other specs")
    args = p.parse_args()
    r = measure(Path(args.repo).resolve(), args.limit, args.other_specs)
    print(json.dumps({k: v for k, v in r.items() if k != "rows"}, indent=2))
    if args.json:
        Path(args.json).write_text(json.dumps(r, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
