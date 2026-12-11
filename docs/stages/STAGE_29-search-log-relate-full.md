# STAGE_29 — search the log: a Relate full-text index and Cypher's SEARCH find decisions and pitfalls by their …

Closed 2026-12-10 · machine `jose`.
This document is a snapshot and is not edited after closing. What is true today lives in `.worklog/`.

## What was done

Goal when it opened: search the log: a Relate full-text index and Cypher's SEARCH find decisions and pitfalls by their words

A decision about an idea, with no file, had no way to be found: `context_for` finds entries by the file they affect. `bitabu build` now puts the log in a Relate full-text index (`entry_text`, on each entry's title and text), and `bitabu log search "<words>"` and the MCP tool `search_log` query it with Cypher's `SEARCH`, best match first, with each entry's state and whether a newer entry replaced it. Tried first on Relate 1.6: the index does not join plurals ("refund" did not find "Refunds"), so each word is also searched in its singular or plural; the query rejects `+`, `-` and `!`, so only words of three letters or more go in, without stop words. The index cannot filter inside `SEARCH`, so the type is filtered after, and decisions, pitfalls and hand-overs come before stages and spec changes. The saved demo store was rewritten with the index, and `bitabu --graph examples/demo-graph log search refund` answers from it. 147 tests pass.

## Decisions

- `2026-12-10-jose-log-spec-s-tasks-searched` — The log and the spec's tasks are searched with Relate full-text indexes, not embeddings: BitaBu calls no AI model.

## Carried to the next stage

Next: routes for a new task (improvement 11), which searches the spec's tasks the same way.

## Commits

- none since the stage opened
- plus 16 uncommitted changes, to commit together with the closing entry
