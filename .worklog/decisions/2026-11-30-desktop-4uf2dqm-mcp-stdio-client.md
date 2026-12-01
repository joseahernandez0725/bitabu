---
type: decision
id: 2026-11-30-desktop-4uf2dqm-mcp-stdio-client
status: confirmed
stage: STAGE_01
affects:
  - src/organized_work/relate_client.py
supersedes: 
---
The tool talks to Relate through `relate serve --mcp stdio`, not a language binding.
Why: same channel the agents use, same on Linux and Windows, nothing to install but the relate binary; parameterized writes ($rows) work.
