# STAGE_26 — the README says the saved demo graph needs Relate 1.6, and how to check and update it

Closed 2026-12-10 · machine `jose`.
This document is a snapshot and is not edited after closing. What is true today lives in `.worklog/`.

## What was done

Goal when it opened: the README says the saved demo graph needs Relate 1.6, and how to check and update it

STAGE_25 saved the demo's graph in `examples/demo-graph/` in the format of Relate 1.6, the version CI and a new install get. Tried on a machine that still had Relate 1.5.0: both commands of the README's section Where the data lives fail with `Failed to open Relate: storage error: unsupported snapshot version 9` (`relate query -d examples/demo-graph --read-only …` and `bitabu --graph examples/demo-graph stale`), and so does `test_saved_graph_is_the_demo_graph`; the other 135 tests pass. A judge who installed Relate before 1.6 would see that error with no clue why. The section now says the saved store needs Relate 1.6 or newer, quotes the error, and says how to check (`relate --version`) and update (run the installer again; Windows as in Install). `bitabu demo` builds its own graph and was checked to work with Relate 1.5, so the README says it works with either version.

## Carried to the next stage

Nothing in the code. Outside the repository: the video's link in the README, the Devpost submission and its tag.

## Commits

- none since the stage opened
- plus 3 uncommitted changes, to commit together with the closing entry
