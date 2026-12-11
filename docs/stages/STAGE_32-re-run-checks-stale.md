# STAGE_32 — re-run the checks of stale tasks

Closed 2026-12-10 · machine `jose`.
This document is a snapshot and is not edited after closing. What is true today lives in `.worklog/`.

## What was done

Goal when it opened: re-run the checks of stale tasks: does a task whose code changed still pass its own verification command

A stale task was a warning (re-read its wording); now it can be a test. `bitabu stale --rerun` (over MCP, `stale_tasks` with `rerun`, 5 tasks by default because some MCP clients cut long calls) runs again the task's own verification command (`` verify: `…` `` in its lines) of each stale task, in the order `stale` lists them, each distinct command once, with the same 15-minute limit and output tail as `verify`. A task without a command of its own gets a `check` line and nothing runs: the repository's command says nothing about one task. It exits 1 when one fails, like `verify`; `--docs --rerun` is refused. Also fixed here: the routes test of STAGE_30 parsed git's date with `fromisoformat`, which on Python 3.10 does not take the trailing `Z`; CI failed on that version only and STAGE_30 had already been merged, so this stage carries the fix and is merged with STAGE_31. 157 tests pass.

## Carried to the next stage

Next: the team's rules in Cypher (improvement 14).

## Commits

- none since the stage opened
- plus 8 uncommitted changes, to commit together with the closing entry
