"""Repeat docs/measurements/2026-12-31-warnings.md: the stale tasks of public repositories at pinned commits.

    python scripts/measure_warnings.py <empty folder> [--only owner/name ...]

Clones each repository listed in labels.json at the commit measured, builds its graph outside the clone (nothing in it
is run), prints the counts next to the measured ones, and checks that each labelled warning is still given. Six at a
time; about two minutes and 1 GB.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from bitabu import queries
from bitabu.build import build
from bitabu.relate_client import Relate

DATA = Path(__file__).resolve().parents[1] / "docs" / "measurements" / "2026-12-31-warnings" / "labels.json"


def measure(work: Path, repo: str, commit: str) -> list[dict]:
    clone = work / repo.split("/")[1]
    if not clone.exists():
        subprocess.run(["git", "-c", "core.hooksPath=/dev/null", "clone", "-q", "--no-checkout",
                        f"https://github.com/{repo}.git", str(clone)], check=True)
    subprocess.run(["git", "-C", str(clone), "-c", "core.hooksPath=/dev/null", "checkout", "-q", "--detach", commit], check=True)
    graph = work / "graphs" / clone.name
    build(clone, graph)
    with Relate(graph, read_only=True) as db:
        return queries.stale_tasks(db)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("workdir", type=Path)
    ap.add_argument("--only", nargs="*", default=[])
    args = ap.parse_args()
    args.workdir.mkdir(parents=True, exist_ok=True)
    data = json.loads(DATA.read_text(encoding="utf-8"))
    chosen = {r: v for r, v in data["repositories"].items() if not args.only or r in args.only}
    with ThreadPoolExecutor(6) as pool:
        found = dict(zip(chosen, pool.map(lambda r: measure(args.workdir.resolve(), r, chosen[r]["commit"]), chosen)))
    differs = 0
    for repo, tasks in found.items():
        pairs = {(t["task"], queries.rel(f["file"])): f for t in tasks for f in t["files"]}
        now = (len(tasks), len(pairs), sum(1 for f in pairs.values() if f["own_changed"]))
        then = tuple(chosen[repo][k] for k in ("stale_tasks", "pairs", "own_changed"))
        lost = [x for x in data["labels"] if x["repo"] == repo.split("/")[1]
                and not (pairs.get((x["task"], x["file"])) or {}).get("own_changed")]
        differs += now != then or bool(lost)
        print(f"{repo}: {now[0]} stale tasks, {now[1]} task-file pairs, {now[2]} with own lines changed"
              + ("" if now == then else f" (measured: {then})") + (f"; {len(lost)} labelled warnings no longer given" if lost else ""))
    return 1 if differs else 0


if __name__ == "__main__":
    sys.exit(main())
