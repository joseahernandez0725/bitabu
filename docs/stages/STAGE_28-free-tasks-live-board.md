# STAGE_28 — free_tasks: the live board enters a Cypher query as a parameter

Closed 2026-12-10 · machine `jose`.
This document is a snapshot and is not edited after closing. What is true today lives in `.worklog/`.

## What was done

Goal when it opened: free_tasks: the live board enters a Cypher query as a parameter, to choose a task that runs into no other chat

Choosing a task now has its own question: `bitabu free` and the MCP tool `free_tasks` list the open tasks of the spec, each with what it would run into right now (a chat that already took it, a chat holding one of its files, or a chat holding a file that usually changes with them), the free ones first. The board stays a file in the git common directory and nothing of it is written to the graph: `coord.live_claims` turns the live claims into a short list, `queries.free_tasks` puts the paths in the graph's `<checkout>/<path>` form and passes the list to one Cypher query as `$claims`, which compares it with each task's routes (the brief's rule) and its `CO_CHANGED` files (the brief's "changes with" rule). Checked first that Relate takes a list of maps as a parameter and filters it with a list comprehension, so the fallback (only a list of paths) was not needed. Tests on the demo: no chats, a taken task, a file that changes with the other task, a chat that only edits a file, a chat that left, an unknown file and a Windows path; 142 tests pass. The README shows the real output in the demo while a chat holds `checkout/5`.

## Decisions

- `2026-12-10-jose-live-board-enters-cypher-as` — The live board enters Cypher as a parameter and stays a file; nothing of the board is written to the graph.

## Carried to the next stage

The brief and the view still join the board in Python, file by file; moving them to the same query is left out on purpose (it gains nothing and changes `test_brief.py`). Next: searching the log (improvement 10).

## Commits

- none since the stage opened
- plus 11 uncommitted changes, to commit together with the closing entry
