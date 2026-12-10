# STAGE_11 — Pitfalls and decisions in force stop the first edit of a file

Closed 2026-12-09 · machine `jose`.
This document is a snapshot and is not edited after closing. What is true today lives in `.worklog/`.

## What was done

Goal when it opened: Pitfalls and decisions in force stop the first edit of a file, so the promise holds even when the agent skips context_for

Improvement 2 of the plan for the submission. Pitfalls and decisions reached the agent only if it obeyed the start message and called `context_for`; now the first time a chat edits a file with entries in force (not superseded, confirmed or proposed, following the renames git saw), the edit stops once and the reason lists them, pitfalls first. When the file is also held by another chat or outside the task, every reason goes in one stop. The agent reads them and makes the edit again, with no person to ask. Shown once per chat and file for the whole chat, kept in the chat's session on the board; the hook reads the log and never opens the graph. Gemini CLI and Codex get the stop in their own words. Six new tests, 106 in all. In a real Claude Code chat in the demo, asked to add a discount to the cart total without a word about BitaBu, the agent had called `context_for` and was still stopped once with the rounding pitfall and the integer-cents decision; it checked its change against both and made the edit again.

## Decisions

- `2026-12-09-jose-pitfalls-stop-edit` — The first time a chat edits a file with pitfalls or decisions in force (not superseded, confirmed or proposed, following renames), the edit stops once and the reason lists them, together with any other reason to stop (the file is held, or outside the task) in one stop; the agent reads them and makes the edit again, with no person to ask. Shown once per chat and file, for the whole chat, kept in the chat's session on the board; the hook reads the log, never the graph.

## Carried to the next stage

Next in the plan: the brief foresees files that change together (improvement 3), and `since_last_sync` repeats a chat's start summary (improvement 8). The extra turn this stop costs, once per chat and file with entries in force, is to be measured.

## Files (4)

- `README.md`
- `src/bitabu/coord.py`
- `src/bitabu/hooks.py`
- `tests/test_coord.py`

## Commits

- `109c79d` Open stage 11: pitfalls and decisions in force stop the first edit of a file, once per chat, with every reason in one stop, tried in a real Claude Code chat
- plus 2 uncommitted changes, to commit together with the closing entry
