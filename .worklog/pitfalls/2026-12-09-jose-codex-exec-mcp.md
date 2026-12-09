---
type: pitfall
id: 2026-12-09-jose-codex-exec-mcp
status: confirmed
stage: STAGE_09
affects:
  - src/bitabu/hooks.py
supersedes: 
---
Codex runs without a person (codex exec) cancel every MCP call that needs an approval; BitaBu's start message tells a chat to call context_for before editing, so such a chat stops before editing and the edit hook never runs. Approve BitaBu's tools in Codex's settings for unattended runs; in the Codex app the person approves them and it works.
