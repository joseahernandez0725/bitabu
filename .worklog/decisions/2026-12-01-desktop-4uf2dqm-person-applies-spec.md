---
type: decision
id: 2026-12-01-desktop-4uf2dqm-person-applies-spec
status: confirmed
stage: STAGE_03D
affects:
  - src/bitabu/spec_edit.py
  - src/bitabu/mcp_server.py
  - src/bitabu/writer.py
supersedes: 
---
Agents read (spec_item) and propose (propose_spec_change); only a person applies or rejects with bitabu spec, and bitabu log confirm refuses a change.
Why: Level 3 of the plan: nothing rewrites the spec on its own; confirming without applying would record an approval of text that is not in the spec.
