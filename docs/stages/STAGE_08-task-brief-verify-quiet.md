# STAGE_08 — Task brief, verify and quiet chats: a chat that takes a spec task gets its routes

Closed 2026-12-09 · machine `jose`.
This document is a snapshot and is not edited after closing. What is true today lives in `.worklog/`.

## What was done

Goal when it opened: Task brief, verify and quiet chats: a chat that takes a spec task gets its routes, its done-when and what to read first

Three ideas taken from Google Antigravity's `/swarm` and C://GHOST Brain, without a coordinator or any AI call. A chat that claims a spec task by its key gets a brief derived from the graph and the spec: its routes, when it is done (the requirements and a verification command) and what to read first; an edit outside what it took is stopped once, like a conflict. `bitabu verify` runs the task's command and adds what only the graph knows about the changed files (docs and task lines left behind, log errors); it reports and never blocks, and its result goes on the board. A chat quiet for 10 minutes that still holds files is pointed out on the board before the 30 minutes release it. A message board between chats was left out: a waiting Claude Code chat runs no hook, so the person would still carry every message. Two real Claude Code chats in the demo took checkout/3 and checkout/5, kept to their routes, verified, and the second was stopped once outside its task and went through when the person agreed in that chat. The first chat did not tick its own task, taking tasks.md for outside its routes: the tasks.md of a task's own spec is now part of it, and the brief says so. 88 tests pass.

## Decisions

- `2026-12-06-jose-task-brief` — A chat takes a spec task by its key (bitabu claim checkout/2, MCP claim): BitaBu derives the brief from the graph and the spec (routes from MENTIONS and IMPLEMENTED_IN, requirements, verification command, pitfalls and decisions), and an edit outside what the chat took is stopped once, like a conflict.
- `2026-12-06-jose-verify-reports` — bitabu verify reports and never blocks: it runs the task's verification command (verify: in tasks.md, else the first line of .bitabu-verify) and adds the docs and task lines the change left behind, and the result goes on the board.

## Carried to the next stage

STAGE_09 starts with the same hooks for Gemini CLI and Codex, so chats of three agents share one board. Still to do at the end: the video, the Devpost page and the submission tag.

## Files (9)

- `README.md`
- `src/bitabu/brief.py`
- `src/bitabu/cli.py`
- `src/bitabu/coord.py`
- `src/bitabu/hooks.py`
- `src/bitabu/mcp_server.py`
- `tests/test_brief.py`
- `tests/test_build.py`
- `tests/test_coord.py`

## Commits

- `fee248d` Open stage 08: claim a spec task to get its brief, bitabu verify, quiet chats pointed out on the board, tried with two real Claude Code chats
- plus 3 uncommitted changes, to commit together with the closing entry
