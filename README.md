# ow — organized work for AI agents (working name)

Specs are written once and start lying. This one stays true with every commit, keeps a log of every stage so nothing is
forgotten, and lets multiple chats or machines work in parallel without stepping on each other.

Built on [Relate](https://relatedb.ai/), the embedded graph database by Neo4j.

> Status: early. Step 1 (the derived graph) works; stale-spec detection, the log and parallel work come next.

## What it does today

`ow build` reads a repository and builds one graph:

- **git history**: `:File`, `:Commit`, `:Person`, `TOUCHED`, `CO_CHANGED`, `AUTHORED`, the same schema as Relate's
  `git-to-graph`. On macOS/Linux it uses the official extension; on Windows, where Relate's extensions are not
  available, a built-in importer writes the same graph. **Same repo, same graph, on Linux and Windows.**
- **specs** in the requirements → design → tasks shape: `:Spec`, `:Requirement` (with acceptance criteria), `:Task`,
  and which requirements each task covers.
- **docs**: every Markdown file, which files it mentions, and the last commit that changed it.
- **links**: the commit that ticked each task's box, and the files that implement it.

The Markdown files stay the source of truth. The graph is derived, rebuilt on each machine, and never committed.

## The project's own log

This repository uses its own format from day one: [`.worklog/`](.worklog/README.md) holds decisions, pitfalls,
hand-overs and stages (one file per entry, never edited, born `proposed`), and [`docs/stages/`](docs/stages/) holds the
snapshot written when each stage closed.

## Install

Requirements: Python 3.10+, git, and the `relate` CLI.

```sh
# Relate (macOS/Linux)
curl -sSfL https://relatedb.ai/install.sh | bash
# Relate (Windows PowerShell)
irm https://relatedb.ai/install.ps1 | iex

relate telemetry off
pip install -e .
```

## Use

```sh
ow build                      # graph in .ow/graph (git-ignored)
ow stats                      # nodes by label
ow query "MATCH (t:Task)-[:COMPLETED_IN]->(c:Commit) RETURN t.key, c.subject LIMIT 5"
```

## Tests

```sh
python -m unittest discover -s tests
```

The tests build a tiny invented repository on the fly; no real project data is used.

## License

MIT
