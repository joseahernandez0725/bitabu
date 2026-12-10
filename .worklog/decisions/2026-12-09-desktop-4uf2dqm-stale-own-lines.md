---
type: decision
id: 2026-12-09-desktop-4uf2dqm-stale-own-lines
status: confirmed
stage: STAGE_20
affects:
  - src/bitabu/ownlines.py
  - src/bitabu/queries.py
  - src/bitabu/build.py
supersedes: 
---
Stale tasks are judged by their own lines: bitabu build runs git blame (-w -M) on each stale task-file pair and stores own_lines, own_changed and other_changed on IMPLEMENTED_IN. A task's own lines are those written from the commit that created the task in tasks.md to the one that ticked it (rule B). bitabu stale and stale_tasks list four groups, most serious first: own lines changed; ticked in a commit shared with other tasks; only other parts changed; only spacing or order. A pair that cannot be judged stays in the first group, and no task stops being reported.
Why: Measured on the demo and ContentBu (130 pairs, 85 stale tasks). Rule A (only the ticking commit's lines) misses the demo's own stale task: checkout/2's code was written before the tick, so A finds 0 of its lines changed and B finds 2 of 6. On ContentBu A and B differ in 3 pairs, and B finds own lines in all 3. Result on ContentBu: 4 tasks with their own lines changed, 61 ticked in a shared commit, 18 where only other parts changed, 2 spacing only. The blame adds about 9 s to ContentBu's build and nothing to BitaBu's.
