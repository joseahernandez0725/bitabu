---
type: pitfall
id: 2026-11-30-desktop-4uf2dqm-task-commits-are-coarse
status: confirmed
stage: STAGE_01
affects:
  - src/organized_work/specs.py
supersedes: 
---
In the sample repo 384 of 393 done tasks were ticked in a commit shared with other tasks, so 'files of the completion commit' over-links (about 16,700 links). Weight by `shared` or require `via_mention` before trusting a link.
