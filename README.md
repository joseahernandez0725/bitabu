# ow — organized work for AI agents (working name)

Specs are written once and start lying. This one stays true with every commit, keeps a log of every stage so nothing is
forgotten, and lets multiple chats or machines work in parallel without stepping on each other.

Built on [Relate](https://relatedb.ai/), the embedded graph database by Neo4j.

> Status: early. The derived graph, stale detection and `context_for` work; the log tools and parallel work come next.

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
ow stale                      # done tasks whose code changed after they were ticked, with the commit that did it
ow stale --docs               # docs that mention code changed after the doc was last edited
ow context src/app/job.py     # what to know before touching a file
ow stats                      # nodes by label
ow query "MATCH (t:Task)-[:COMPLETED_IN]->(c:Commit) RETURN t.key, c.subject LIMIT 5"
```

Every warning comes with evidence: *"stopped being true in this commit"*, never *"the model thinks…"*. Whether the
text is really wrong is for the agent to read and for you to approve.

## Any agent

`ow mcp` serves `context_for`, `stale_tasks` and `stale_docs` over MCP stdio, so Claude Code, Codex, Gemini CLI,
Cursor or Kiro can use the same graph. For Claude Code, in the repository:

```sh
claude mcp add ow -- ow mcp
```

Other agents take the same command (`ow mcp`) in their MCP settings.

## Tests

```sh
python -m unittest discover -s tests
```

The tests build a tiny invented repository on the fly; no real project data is used.

## License

Apache-2.0
