# STAGE_18 — Stages and teams as relations in the graph

Closed 2026-12-09 · machine `desktop-4uf2dqm`.
This document is a snapshot and is not edited after closing. What is true today lives in `.worklog/`.

## What was done

Goal when it opened: Stages and teams as relations in the graph: bitabu build writes each stage's commits and tasks and the machine of each stage entry, and the view reads them with Cypher instead of working them out from git

Improvement 1 of the plan for the submission. The view used to work out in Python, from git's order, which commits and tasks belonged to each stage and who owned it; now `bitabu build` writes those definitions as relations (a new module, stagegraph): each stage's commits (`IN_STAGE`, in git's order, to the entry that opened the stage), the tasks it revisited or left stale (`IN_STAGE` with the effect, and `LEFT_STALE` from the commit), the commit that added each entry (`ADDED_IN`), each entry's stage (`PART_OF`) and the machine in a stage entry's id (`ON_MACHINE` to a `Machine`). The view reads stages, teams, commits and the log with Cypher; only the board of chats stays live. Before changing anything, the output of the view's data was saved for the demo and for BitaBu's own repository (31 stages, 102 commits), and it is identical afterwards. `bitabu graph --serve` now rebuilds when a log file changes too, so a stage just opened shows without a commit. A first version made the build's index step go from 2 to 19 seconds on Windows (one git call per entry); one `git log` for the whole log brought it to 1.6. The README's "See it" says again that every panel is a graph query, and "Why a graph" has a fourth query, run by the tests like the other three. 123 tests.

## Decisions

- `2026-12-09-desktop-4uf2dqm-stages-as-relations` — Stages and teams are relations in the graph: bitabu build writes, with the definitions already in force, each stage's commits (Commit IN_STAGE the entry that opened it, in git's order), the tasks it revisited or left stale (Task IN_STAGE with the effect; Commit LEFT_STALE Task), the commit that added each entry (ADDED_IN), each entry's stage (PART_OF) and the machine in a stage entry's id (ON_MACHINE a Machine). The view reads stages, teams, commits and the log with Cypher; only the board of chats is read live. bitabu graph --serve rebuilds when HEAD moves or a log file changes.

## Carried to the next stage

Next in the plan: the demo with a second person on another machine and a hand-over, and the schema diagram (7b and 7a); then stale tasks judged by their own lines (4) and a measurement anyone can repeat (5).

## Files (7)

- `README.md`
- `src/bitabu/build.py`
- `src/bitabu/graph_html.py`
- `src/bitabu/stagegraph.py`
- `src/bitabu/view_data.py`
- `tests/test_graph_html.py`
- `tests/test_readme_queries.py`

## Commits

- `0b0b617` Open stage 18: stages and teams as relations in the graph, written by bitabu build and read by the view with Cypher; a fourth query in Why a graph
- plus 3 uncommitted changes, to commit together with the closing entry
