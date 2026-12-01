---
type: decision
id: 2026-12-01-desktop-4uf2dqm-agents-propose-people-confirm
status: confirmed
stage: STAGE_03B
affects:
  - src/bitabu/mcp_server.py
  - src/bitabu/writer.py
supersedes: 
---
Agents can only propose log entries; only a person confirms them, so the MCP server has no confirm tool.
Why: An entry must not count until a human approves it: the agent proposes, the code verifies, the person approves.
