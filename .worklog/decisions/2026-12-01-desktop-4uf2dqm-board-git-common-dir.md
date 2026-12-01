---
type: decision
id: 2026-12-01-desktop-4uf2dqm-board-git-common-dir
status: confirmed
stage: STAGE_04A
affects:
  - src/bitabu/coord.py
supersedes: 
---
Sessions and claims live in <git-common-dir>/bitabu/sessions.json under a lock file: shared by every worktree of the repository on this machine, never committed, not in the Relate graph.
Why: Each chat should work in its own worktree, so the board must be shared across worktrees; many short-lived hooks write at once, and a Relate store admits a single writer.
