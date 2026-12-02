# STAGE_05E — Renamed paths in the log: entries stay immutable, log check stops …

Closed 2026-12-01 · machine `desktop-4uf2dqm`.
This document is a snapshot and is not edited after closing. What is true today lives in `.worklog/`.

## What was done

Goal when it opened: Renamed paths in the log: entries stay immutable, log check stops warning about followed renames, log list shows the current path

The finishing plan asked for `bitabu log check` without warnings on this repository and for the old
`src/organized_work/…` paths in the log to be dealt with. The owner chose to keep entries immutable instead of
rewriting them. So `log check` now warns only about what a person can fix: the 16 `affects` paths git saw renamed, and
the 3 citations in closed stage snapshots of decisions superseded after those stages closed (`mit-license`,
`working-name-ow`, `stale-filter`), became notes, summarised in one line and listed with `--verbose`. A live doc citing a
superseded entry is still a warning. `bitabu log list` shows each `affects` path with its current name after a rename.
Result on this repository: 0 errors, 0 warnings. Tests: 63 of 63.

## Decisions

- `2026-12-01-desktop-4uf2dqm-warnings-only-fixable` — bitabu log check warns only about what a person can fix. A path git saw renamed, and a citation in a closed stage snapshot of an entry superseded after it closed, are notes: summarised in one line, listed with --verbose, and log list shows each old path with its current one. Entries are never rewritten.

## Carried to the next stage

- Next (STAGE_05F): the README rework (step 5): problem first, Try it, Results, Why a graph, the three pillars, commands
  and MCP tools, platforms, built during the hackathon, AI use, what we got wrong.
- A reader who opens an entry file still sees the old path in its text; `log list` and `log check --verbose` explain it.

## Files (4)

- `README.md`
- `src/bitabu/cli.py`
- `src/bitabu/worklog.py`
- `tests/test_worklog.py`

## Commits

- `6bbb01e` log check: warnings only for what a person can fix; followed renames and snapshot citations become notes
- `c284802` Propose stage 05E decision with bitabu log propose
- plus 2 uncommitted changes, to commit together with the closing entry
