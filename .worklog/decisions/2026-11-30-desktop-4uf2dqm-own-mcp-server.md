---
type: decision
id: 2026-11-30-desktop-4uf2dqm-own-mcp-server
status: confirmed
stage: STAGE_02
affects:
  - src/organized_work/mcp_server.py
supersedes: 
---
Our own MCP server (`ow mcp`) exposes named tools (context_for, stale_tasks, stale_docs); raw Cypher stays available through `relate serve --mcp`.
Why: agents get short, ready answers (~340 tokens for a file's context) instead of writing Cypher; each call opens the graph read-only, so `ow build` and hooks are never blocked. Settles open question 2 of the plan.
