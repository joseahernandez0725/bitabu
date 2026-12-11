# STAGE_30 — routes for a new task: the files that done tasks with similar words changed

Closed 2026-12-10 · machine `jose`.
This document is a snapshot and is not edited after closing. What is true today lives in `.worklog/`.

## What was done

Goal when it opened: routes for a new task: the files that done tasks with similar words changed, from a Relate full-text index on the tasks

A task that named no file had a brief that said "claim the files you edit", `take` refused it, and the board could warn of nothing. `bitabu build` now puts the spec's tasks in a Relate full-text index (`task_text`), and the brief of a task with no routes lists the likely files: those that done tasks with similar words changed (`SEARCH` on the index, then their `IMPLEMENTED_IN` by the routes rule), each with the tasks it comes from. They are suggestions with their reason, never routes: `take` without files is still refused, now naming them, and nothing is claimed for the chat. `bitabu routes "<words>"` asks the same for work outside the spec. Found while testing: every task's text carries its `_Requirements: …_` line, so the word "requirements" matched every task; that line is left out of the words. Words, not vectors: BitaBu still calls no AI model. Not done: the measurement on facka/tomation the plan proposed, so Results says nothing about it. 152 tests pass; the saved demo store carries the new index.

## Carried to the next stage

Measuring the suggestions on a public repository is left for later. Next: a comment on each pull request (improvement 12).

## Commits

- none since the stage opened
- plus 14 uncommitted changes, to commit together with the closing entry
