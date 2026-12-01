---
type: pitfall
id: 2026-11-30-desktop-4uf2dqm-mcp-statement-param
status: confirmed
stage: STAGE_00
affects:
  - src/organized_work/relate_client.py
supersedes: 
---
Relate's MCP tools take `statement` (not `query`) and `parameters`; a `rows` array feeds $rows.
