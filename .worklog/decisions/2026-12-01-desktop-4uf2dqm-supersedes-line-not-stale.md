---
type: decision
id: 2026-12-01-desktop-4uf2dqm-supersedes-line-not-stale
status: confirmed
stage: STAGE_05A
affects:
  - src/bitabu/worklog.py
supersedes: 
---
A doc line that names both an entry and the entry that replaced it is a record of the change, not a stale citation.
Why: Stage documents list 'new supersedes old'; flagging them was a false positive found by the clean-install check.
