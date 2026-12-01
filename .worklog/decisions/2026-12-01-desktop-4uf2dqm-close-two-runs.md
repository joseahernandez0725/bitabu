---
type: decision
id: 2026-12-01-desktop-4uf2dqm-close-two-runs
status: confirmed
stage: STAGE_03C
affects:
  - src/bitabu/stages.py
supersedes: 
---
Closing a stage takes two runs of bitabu stage close: the first drafts the stage document from the log and git, the second checks the reviewed document and writes the closing entry.
Why: The person always reviews and adds what only they know; the tool never closes a stage on its own draft.
