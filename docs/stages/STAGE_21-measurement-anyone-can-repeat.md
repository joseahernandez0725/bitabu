# STAGE_21 — A measurement anyone can repeat

Closed 2026-12-09 · machine `desktop-4uf2dqm`.
This document is a snapshot and is not edited after closing. What is true today lives in `.worklog/`.

## What was done

Goal when it opened: A measurement anyone can repeat: a script runs each question several times with claude -p on two copies of a public repository, with and without BitaBu, and records turns, tokens and recall against a hand-made list

Improvement 5 of the plan for the submission. The README's Results now come from a measurement anyone can repeat. `scripts/measure_agents.py` clones facka/tomation (public, MIT, 42 specs) twice at 563c2fe, adds BitaBu to one copy, asks each question 5 times with `claude -p`, isolated so the copy without BitaBu never gets its tools even with the plugin installed for the user, reads turns and tokens from Claude Code's JSON output, and scores each answer against a hand-made list. With Opus, the stale-tasks question took 5 turns instead of 10, 50% fewer input tokens and 22 s instead of 77, with the same or better recall; before an edit, 36% fewer input tokens and 45 s instead of 63, with as many turns. Two lessons: the first list had a parent task and its subtask the wrong way round, fixed in the open after three runs; and in three runs (one with BitaBu, two without) the agent listed only the first groups of stale tasks, so `bitabu stale` now says every listed task is stale. Running it also showed that a `claude` started from inside a Claude Code session inherits that session's login, which the script now clears. The 2026-12-01 measurement stays as history. 135 tests.

## Decisions

- `2026-12-09-desktop-4uf2dqm-repeatable-measurement` — The README's Results come from a measurement anyone can repeat: scripts/measure_agents.py asks each question 5 times with claude -p in two copies of facka/tomation at 563c2fe, with BitaBu and without, isolated with --strict-mcp-config and --setting-sources project,local, reads turns and tokens from Claude Code's JSON output and scores each answer against a hand-made list (scripts/measure_agents_expected.json). Reported as median and range; the 2026-12-01 measurement stays as history. bitabu stale now says that every listed task is stale when it shows several groups.

## Carried to the next stage

Main is frozen on 11 December at 6:00 AM PST for the video and the submission: the video link in the README, Devpost and the submission-relate tag.

## Files (9)

- `README.md`
- `docs/measurements/2026-12-09-tomation.md`
- `docs/measurements/2026-12-09-tomation/runs.json`
- `docs/measurements/2026-12-09-tomation/table.md`
- `scripts/measure_agents.py`
- `scripts/measure_agents_expected.json`
- `src/bitabu/queries.py`
- `tests/test_measure_agents.py`
- `tests/test_ownlines.py`

## Commits

- `ceead40` Open stage 21: a measurement anyone can repeat, five runs per question on a public repository with and without BitaBu
- plus 2 uncommitted changes, to commit together with the closing entry
