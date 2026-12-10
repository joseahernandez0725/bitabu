# STAGE_13 — since_last_sync after the start: asked again with the chat's session id

Closed 2026-12-09 · machine `jose`.
This document is a snapshot and is not edited after closing. What is true today lives in `.worklog/`.

## What was done

Goal when it opened: since_last_sync after the start: asked again with the chat's session id, it repeats that chat's start summary, with whatever arrived since

Improvement 8 of the plan for the submission, found while preparing the video. The start hook summarised since the machine's mark and moved it, so an agent that obeyed the tool's description (call it when you start) got 'no new commits', and two summaries that contradicted each other. Now each chat's start keeps the mark its summary started from, under the board's lock (two chats starting at once could overwrite each other) and for a day, and since_last_sync called with that session id summarises from there: the start summary again, plus whatever arrived since. Without an id, or with an unknown one, it answers as before; `bitabu sync` and `--peek` are unchanged. The start message says the summary is since_last_sync and how to refresh it. Five new tests, 114 in all. The first real chat did not tell the two behaviours apart, since the demo had no new commits; with the demo's mark reset, a second chat got six commits at the start, the same six from the tool with its session id, and 'no new commits' without it.

## Decisions

- `2026-12-09-jose-since-last-sync-session` — Each chat's start keeps the mark its summary started from (sync.mark with the session id, under the board's lock, kept for a day), and since_last_sync called with that session id summarises from there: the start summary again, plus whatever arrived since. Without an id, or with an unknown one, it answers from the machine's mark as before, so an agent with only MCP keeps working; bitabu sync and --peek are unchanged.

## Carried to the next stage

The three low-effort improvements of the plan are done (pitfalls on edit, foreseen clashes, since_last_sync). Next: the README for the submission, then the video. Close the test chats left on the demo's board.

## Files (6)

- `README.md`
- `src/bitabu/coord.py`
- `src/bitabu/hooks.py`
- `src/bitabu/mcp_server.py`
- `src/bitabu/sync.py`
- `tests/test_sync.py`

## Commits

- `6605d5b` Open stage 13: since_last_sync with the chat's session id repeats its start summary with whatever arrived since, tried in a real Claude Code chat
- plus 2 uncommitted changes, to commit together with the closing entry
