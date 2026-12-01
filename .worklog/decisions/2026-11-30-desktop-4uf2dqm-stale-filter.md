---
type: decision
id: 2026-11-30-desktop-4uf2dqm-stale-filter
status: confirmed
stage: STAGE_02
affects:
  - src/organized_work/specs.py
supersedes: 
---
A done task is reported stale only through files both changed in its completion commit and mentioned in its text, by a later commit outside that spec's own work.
Why: on the sample repo the naive rule flags 92% of done tasks; the filtered rule flags about 40, and the ones reviewed are real.
