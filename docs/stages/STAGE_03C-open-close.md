# STAGE_03C — Open and close stages from the tool, and draft the stage document …

Closed 2026-12-01 · machine `desktop-4uf2dqm`.
This document is a snapshot and is not edited after closing. What is true today lives in `.worklog/`.

## What was done

Goal when it opened: open and close stages from the tool, and draft the stage document from the log and git; refuse to close while the stage has proposed entries.

Stages are now opened and closed by BitaBu itself. `bitabu stage close` drafts the stage document from what the log
and git already know (goal, decisions and pitfalls in force, what changed, hand-overs, commits and files), the person
finishes it, and a second run checks it and writes the closing entry. A stage cannot close with proposed entries, with
errors in the log, or on an unreviewed draft. This is the first stage closed with the tool: its first draft cut the
title in the middle of a phrase, which was fixed before closing. Tests: 32 of 32.

## Decisions

- `2026-12-01-desktop-4uf2dqm-close-two-runs` — Closing a stage takes two runs of bitabu stage close: the first drafts the stage document from the log and git, the second checks the reviewed document and writes the closing entry.
- `2026-12-01-desktop-4uf2dqm-one-open-stage` — Only one stage is open at a time, and it does not close while it has proposed entries or the log has errors; the closing entry supersedes the opening one.
- `2026-12-01-desktop-4uf2dqm-stage-commits-files` — The stage document lists the commits after the one that opened the stage, and the files they touched (deleted files left out).

## Carried to the next stage

- STAGE_03D: level 3 of the plan — propose changes to the text of tasks and requirements (the agent proposes the
  new wording with its reason, the person approves, the `.md` changes in a commit).
- Still open from earlier stages: hooks (session start, before edit, commit, chat close), parallel work (claims,
  sessions), `stale_tasks` following renames, a live test with a second agent (Codex or Gemini CLI) and on Linux.

## Files (4)

- `README.md`
- `src/bitabu/cli.py`
- `src/bitabu/stages.py`
- `tests/test_stages.py`

## Commits

- `20e28a9` Stage 03C: bitabu stage open/close/status; the stage document is drafted from the log and git
- `646768e` Propose stage 03C decisions with bitabu log propose
- plus 6 uncommitted changes, to commit together with the closing entry
