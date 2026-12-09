---
type: decision
id: 2026-12-06-jose-verify-reports
status: confirmed
stage: STAGE_08
affects:
  - src/bitabu/brief.py
  - src/bitabu/mcp_server.py
supersedes: 
---
bitabu verify reports and never blocks: it runs the task's verification command (verify: in tasks.md, else the first line of .bitabu-verify) and adds the docs and task lines the change left behind, and the result goes on the board.
Why: The person approves; a check that blocked release or editing would turn a warning tool into a gate. A message board between chats was left out: a waiting Claude Code chat runs no hook, so the person would still carry every message.
