---
type: decision
id: 2026-12-09-jose-since-last-sync-session
status: confirmed
stage: STAGE_13
affects:
  - src/bitabu/sync.py
  - src/bitabu/mcp_server.py
  - src/bitabu/hooks.py
supersedes: 
---
Each chat's start keeps the mark its summary started from (sync.mark with the session id, under the board's lock, kept for a day), and since_last_sync called with that session id summarises from there: the start summary again, plus whatever arrived since. Without an id, or with an unknown one, it answers from the machine's mark as before, so an agent with only MCP keeps working; bitabu sync and --peek are unchanged.
Why: The start hook moved the mark, so an agent that obeyed 'call it when you start' got 'no new commits' and two summaries that contradicted each other; a judge trying it by hand saw the same. Two chats starting at once could also overwrite each other's mark without a lock.
