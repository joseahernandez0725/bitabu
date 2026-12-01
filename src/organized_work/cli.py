"""Command line: `ow build`, `ow query`, `ow stats`."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .build import build, default_graph
from .relate_client import Relate, RelateError

STATS = """
MATCH (n) UNWIND labels(n) AS label
RETURN label, count(*) AS nodes ORDER BY label
"""


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="ow", description="Organized work for AI agents, on Relate.")
    parser.add_argument("--repo", type=Path, default=Path("."), help="repository to read (default: .)")
    parser.add_argument("--graph", type=Path, help="graph directory (default: <repo>/.ow/graph)")
    sub = parser.add_subparsers(dest="cmd", required=True)

    b = sub.add_parser("build", help="rebuild the graph from the repo")
    b.add_argument("--importer", choices=("auto", "builtin", "official"), default="auto")
    q = sub.add_parser("query", help="run a read-only Cypher query")
    q.add_argument("statement")
    sub.add_parser("stats", help="count nodes by label")

    args = parser.parse_args(argv)
    graph = args.graph or default_graph(args.repo.resolve())
    try:
        if args.cmd == "build":
            print(json.dumps(build(args.repo, args.graph, args.importer), indent=2, ensure_ascii=False))
        else:
            if not graph.exists():
                print(f"no graph at {graph}; run `ow build` first", file=sys.stderr)
                return 2
            with Relate(graph, read_only=True) as db:
                rows = db.read(STATS if args.cmd == "stats" else args.statement)
            for row in rows:
                print(json.dumps(row, ensure_ascii=False))
    except RelateError as exc:
        print(f"relate: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
