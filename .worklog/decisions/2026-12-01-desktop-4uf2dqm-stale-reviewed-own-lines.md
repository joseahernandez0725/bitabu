---
type: decision
id: 2026-12-01-desktop-4uf2dqm-stale-reviewed-own-lines
status: confirmed
stage: STAGE_05A
affects:
  - src/bitabu/specs.py
  - src/bitabu/queries.py
  - tests/test_revisits.py
supersedes: 2026-11-30-desktop-4uf2dqm-stale-filter
---
A done task is stale when a file it implements changed after it was ticked and no commit changed the task's own lines in tasks.md at that time or later ((:Commit)-[:REVISITED]->(:Task)); edits to other tasks in the same file do not count as a review.
Why: Paired measurement round 2: the old rule (any edit of the spec's tasks.md is a review) missed 2.2, 1.1, 4.1, 3.3; after the fix the rerun found all but 4.3, in 3 turns instead of 19 and -35% context.
