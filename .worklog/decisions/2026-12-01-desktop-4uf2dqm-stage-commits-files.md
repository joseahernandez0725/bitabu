---
type: decision
id: 2026-12-01-desktop-4uf2dqm-stage-commits-files
status: confirmed
stage: STAGE_03C
affects:
  - src/bitabu/stages.py
supersedes: 
---
The stage document lists the commits after the one that opened the stage, and the files they touched (deleted files left out).
Why: The opening commit usually carries the previous stage's closing; deleted files would fail the document check.
