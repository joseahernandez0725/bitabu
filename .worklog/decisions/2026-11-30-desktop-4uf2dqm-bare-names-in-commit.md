---
type: decision
id: 2026-11-30-desktop-4uf2dqm-bare-names-in-commit
status: confirmed
stage: STAGE_02
affects:
  - src/organized_work/specs.py
supersedes: 
---
A bare file name in a task (`limits.py`) links to a file only when exactly one file of the task's completion commit has that name.
Why: the stage 00 script matched bare names anywhere (ambiguous) and the stage 01 graph ignored them (16 real warnings lost); inside the completion commit they are unambiguous. Strict stale tasks on the sample repo: 39 -> 66.
