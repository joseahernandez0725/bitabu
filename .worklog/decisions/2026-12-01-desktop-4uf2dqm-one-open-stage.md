---
type: decision
id: 2026-12-01-desktop-4uf2dqm-one-open-stage
status: confirmed
stage: STAGE_03C
affects:
  - src/bitabu/stages.py
  - src/bitabu/writer.py
supersedes: 
---
Only one stage is open at a time, and it does not close while it has proposed entries or the log has errors; the closing entry supersedes the opening one.
Why: New entries go to the open stage without asking, and a closed stage is a finished, approved snapshot.
