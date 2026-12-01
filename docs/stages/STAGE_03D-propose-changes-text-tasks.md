# STAGE_03D — Propose changes to the text of tasks and requirements: the agent …

Closed 2026-12-01 · machine `desktop-4uf2dqm`.
This document is a snapshot and is not edited after closing. What is true today lives in `.worklog/`.

## What was done

Goal when it opened: Propose changes to the text of tasks and requirements: the agent proposes the new wording with its reason, the person approves, the .md changes in a commit

Level 3 of the plan: when the code moved on, the spec can follow, but never on its own. An agent reads the exact
wording of a requirement or task (`spec_item`) and proposes new wording with its reason and evidence commit
(`propose_spec_change`); the proposal is a `change` entry with the exact old and new text. Only the person applies it
(`bitabu spec apply`, which edits the `.md` only if the old text is still there exactly, and keeps the file's line
endings) or rejects it. On a play copy of the sample repo, requirement `business-data/4.5` was made precise after
commit `6a404b4` (the code layer reaches idempotence in one call): one proposal, one applied line in
`requirements.md`, 0 log errors. With this, pillar 2 (the log) is complete: read and verify (03A), propose and confirm
(03B), open and close stages (03C), change the spec (03D). Tests: 39 of 39; a test-date bug that only appeared with the
whole suite was found and fixed. Closing this stage also caught a false positive in the document check (the spec key
`business-data/4.5` was taken for a missing file); it now counts only paths ending in a file extension.

## Decisions

- `2026-12-01-desktop-4uf2dqm-person-applies-spec` — Agents read (spec_item) and propose (propose_spec_change); only a person applies or rejects with bitabu spec, and bitabu log confirm refuses a change.
- `2026-12-01-desktop-4uf2dqm-spec-change-entries` — A proposed change to a spec is a log entry of type change that records the exact old and new wording; applying it edits the .md only if the old text is still there exactly once, otherwise it must be rejected and proposed again.

## Pitfalls

- `2026-12-01-desktop-4uf2dqm-test-dates-timedelta` — Test commits get one day later each across the whole suite; build the date with timedelta, never as a day number, or the suite breaks past the 31st commit with a git error 128 that only shows when all tests run together.

## Carried to the next stage

- STAGE_04 (pillar 3, parallel work): sessions, `claim` / `claims`, the warning hook before editing a file another
  chat holds, and the hand-over draft when a chat closes.
- STAGE_05 (delivery): `since_last_sync()` and the session-start hook, the dated token measurement, README, video,
  Devpost. Deadline to confirm on Devpost (11 Dec according to a community post).
- Still open: `stale_tasks` following renames; a live test with a second agent (Codex or Gemini CLI) and on Linux.

## Files (8)

- `README.md`
- `src/bitabu/cli.py`
- `src/bitabu/mcp_server.py`
- `src/bitabu/spec_edit.py`
- `src/bitabu/worklog.py`
- `src/bitabu/writer.py`
- `tests/test_build.py`
- `tests/test_spec_edit.py`

## Commits

- `860817d` Stage 03D: propose, apply and reject changes to the wording of requirements and tasks
- `cf14cbe` Propose stage 03D decisions and pitfall with bitabu log propose
- plus 4 uncommitted changes, to commit together with the closing entry
