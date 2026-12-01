---
type: pitfall
id: 2026-11-30-desktop-4uf2dqm-same-spec-commits
status: confirmed
stage: STAGE_02
affects:
  - src/organized_work/queries.py
supersedes: 
---
Count a later change against a task only if the commit did not touch that spec's tasks.md; otherwise the spec's own next tasks (already reviewed work) show up as 'changed since done'. stale_tasks and context_for must use the same rule.
