"""Command line: `bitabu build`, `bitabu stale`, `bitabu context`, `bitabu mcp`, `bitabu query`, `bitabu stats`."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import queries
from .build import build, default_graph
from .relate_client import Relate, RelateError

STATS = """
MATCH (n) UNWIND labels(n) AS label
RETURN label, count(*) AS nodes ORDER BY label
"""


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="bitabu", description="BitaBu: plan, record, coordinate. Organized work for AI agents, on Relate.")
    parser.add_argument("--repo", type=Path, default=Path("."), help="repository to read (default: .)")
    parser.add_argument("--graph", type=Path, help="graph directory (default: <repo>/.bitabu/graph)")
    sub = parser.add_subparsers(dest="cmd", required=True)

    b = sub.add_parser("build", help="rebuild the graph from the repo")
    b.add_argument("--importer", choices=("auto", "builtin", "official"), default="auto")
    s = sub.add_parser("stale", help="tasks and docs that stopped being true, with the commit that did it")
    s.add_argument("--docs", action="store_true", help="docs instead of tasks")
    s.add_argument("--loose", action="store_true", help="tasks: also files only mentioned, not in the completion commit")
    s.add_argument("--limit", type=int, default=20)
    s.add_argument("--json", action="store_true")
    c = sub.add_parser("context", help="what to know before touching a file")
    c.add_argument("path")
    c.add_argument("--json", action="store_true")
    sub.add_parser("mcp", help="serve the tools over MCP stdio (for any agent)")
    q = sub.add_parser("query", help="run a read-only Cypher query")
    q.add_argument("statement")
    sub.add_parser("stats", help="count nodes by label")

    args = parser.parse_args(argv)
    repo = args.repo.resolve()
    graph = (args.graph or default_graph(repo)).resolve()
    try:
        if args.cmd == "build":
            print(json.dumps(build(repo, graph, args.importer), indent=2, ensure_ascii=False))
            return 0
        if args.cmd == "mcp":
            from .mcp_server import serve
            serve(repo, graph)
            return 0
        if not graph.exists():
            print(f"no graph at {graph}; run `bitabu build` first", file=sys.stderr)
            return 2
        with Relate(graph, read_only=True) as db:
            if args.cmd == "stale":
                if args.docs:
                    rows = queries.stale_docs(db)
                    text = queries.format_stale_docs(rows, args.limit)
                else:
                    rows = queries.stale_tasks(db, strict=not args.loose)
                    text = queries.format_stale_tasks(rows, args.limit)
                print(json.dumps(rows, indent=2, ensure_ascii=False) if args.json else text)
            elif args.cmd == "context":
                ctx = queries.context_for(db, repo.name, args.path)
                print(json.dumps(ctx, indent=2, ensure_ascii=False) if args.json else queries.format_context(ctx))
            else:
                for row in db.read(STATS if args.cmd == "stats" else args.statement):
                    print(json.dumps(row, ensure_ascii=False))
    except RelateError as exc:
        print(f"relate: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
