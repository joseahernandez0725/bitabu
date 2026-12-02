---
type: decision
id: 2026-12-01-desktop-4uf2dqm-view-stage-tasks-commits
status: proposed
stage: STAGE_05G
affects:
  - src/bitabu/view_data.py
supersedes: 
---
A stage's tasks are those whose own lines in tasks.md a commit of the stage changed (REVISITED: created, ticked or revised while it was open), so a task can sit in several stages; a stage's commits run from the one that opened it (unless that commit also closed another stage) to the one that closed it, or HEAD; each commit shows whether it revisited a task, left one stale, or touched none.
Why: These follow from facts already in the graph and git, and a task in two stages is what makes the view a graph rather than a tree.
