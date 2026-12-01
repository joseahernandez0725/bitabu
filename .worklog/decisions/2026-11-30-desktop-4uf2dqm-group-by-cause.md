---
type: decision
id: 2026-11-30-desktop-4uf2dqm-group-by-cause
status: confirmed
stage: STAGE_02
affects:
  - src/organized_work/queries.py
supersedes: 
---
Stale-task reports start with the commits that left the most tasks unreviewed.
Why: on the sample repo one commit ('hosted demo') accounts for 13 stale tasks; the cause is easier to act on than a list of tasks.
