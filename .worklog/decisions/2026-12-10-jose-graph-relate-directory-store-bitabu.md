---
type: decision
id: 2026-12-10-jose-graph-relate-directory-store-bitabu
status: confirmed
stage: STAGE_36
affects:
  - src/bitabu/relate_client.py
  - src/bitabu/build.py
supersedes: 2026-11-30-desktop-4uf2dqm-directory-store
---
The graph is a Relate directory store (.bitabu/graph), never a single .rl file: chats and MCP calls open it with --read-only while bitabu build or the live view writes it. The hooks never open the graph.
Why: a .rl file with a writer open refuses every other process, even readers; the hooks read git, the log and the board instead, so every edit stays fast
