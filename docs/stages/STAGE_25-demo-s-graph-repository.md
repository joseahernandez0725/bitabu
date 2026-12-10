# STAGE_25 — the demo's graph in the repository, a Relate directory store judges can open without building it

Closed 2026-12-10 · machine `desktop-4uf2dqm`.
This document is a snapshot and is not edited after closing. What is true today lives in `.worklog/`.

## What was done

Goal when it opened: the demo's graph in the repository, a Relate directory store judges can open without building it

The hackathon asks for a persistent Relate store judges can inspect, in the repository or in the demo video. A project's graph is derived and never committed, so the demo's graph is now saved in `examples/demo-graph/` (65 nodes, 297 relationships, 35 KB): Relate opens it read-only as it is in git, and `bitabu --graph examples/demo-graph stale` answers without building anything. The README has a section, Where the data lives, with the mode and why. Found on the way: Relate opens a store read-only only when its two `.cypherlite.lock` files are there (without the root one: "requires an existing database"; without the one in `wal/`: "requires an existing WAL"), so those stay and only the `.cypherlite.writer` markers are left out. Two builds of the demo give the same data but Parquet files with new random names, so the test compares the saved graph with a fresh build by its nodes, relationships and properties, runs the README's four queries on it, and checks that opening it changes no file. `.gitattributes` keeps its bytes as Relate wrote them.

## Carried to the next stage

When the demo changes, `python scripts/save_demo_graph.py` rewrites the copy; the test says so if it is forgotten. Outside the repository: the Devpost draft (saved, not submitted) can now give `examples/demo-graph/` as the path to the store; the video and its link, and the submission tag.

## Commits

- none since the stage opened
- plus 14 uncommitted changes, to commit together with the closing entry
