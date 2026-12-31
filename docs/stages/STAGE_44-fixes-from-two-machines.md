# STAGE_44 — Fixes from two machines sharing one repository

Closed 2026-12-31 · machine `jose`.
This document is a snapshot and is not edited after closing. What is true today lives in `.worklog/`.

## What was done

Goal when it opened: Fixes from two machines sharing one repository

Two machines (Linux and Windows) built CoordiBu on one repository and noted each friction with BitaBu. Commit `9e96835`, made before this stage was opened, fixes nine of those points: a stage number used on another branch is refused, one stage per machine instead of per repository, closing accepts paths of the stage's folders and of other branches, closing can commit, claims take folders and are released with their stage, context shows commits the graph does not have, and new entries are dated in UTC. The first CI run then failed: Relate 1.7.0 limits each answer to 100 rows, so an exported graph lost relationships without saying so. `e176781` turns that limit off and makes a cut answer an error. The pull request's CI passed on Linux, macOS and Windows with Relate 1.7.0, 184 tests each. Not tried with two real machines.

## Decisions

- `2026-12-28-jose-one-open-stage-per-machine` — Each machine has at most one stage open at a time: another machine's open stage does not block opening one, and new entries go to this machine's stage (or, when it has none, to the most recent one open elsewhere). A stage still does not close while it has proposed entries or the log has errors, and the closing entry supersedes the opening one.

## Changed during the stage

- `2026-12-28-jose-one-open-stage-per-machine` supersedes `2026-12-01-desktop-4uf2dqm-one-open-stage`

## Carried to the next stage

The points about stale answers and lost work (8 and 14, already on the branch `mejoras-bitabu-2`), then task owners, messages between machines and decisions after a closed stage (4, 5 and 6). Left out of the applied points: number ranges per machine, a way to cite a file of another repository, and routes on `stage open`.

## Files (2)

- `src/bitabu/relate_client.py`
- `tests/test_relate_client.py`

## Commits

- `9e96835` Fixes from two machines sharing one repository (CoordiBu's list), before the stage was opened
- `8bd9b1a` Open stage 44: fixes from two machines sharing one repository
- `e176781` Read whole answers from Relate 1.7.0
- plus 1 uncommitted changes, to commit together with the closing entry
