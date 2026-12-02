---
type: pitfall
id: 2026-12-01-desktop-4uf2dqm-reviewed-means-own-lines
status: confirmed
stage: STAGE_05A
affects:
  - src/bitabu/specs.py
  - src/bitabu/queries.py
supersedes: 
---
A later commit that edits tasks.md for other tasks does not mean this task was reviewed; stale_tasks must count a task as reviewed only when that commit changed the task's own lines. Round 2 of the paired measurement missed 2.2, 1.1, 4.1, 4.3 and 3.3 because of this.
