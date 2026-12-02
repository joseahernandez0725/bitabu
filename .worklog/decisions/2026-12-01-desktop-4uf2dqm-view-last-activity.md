---
type: decision
id: 2026-12-01-desktop-4uf2dqm-view-last-activity
status: confirmed
stage: STAGE_05G
affects:
  - src/bitabu/view_data.py
supersedes: 
---
A team's last activity is the latest of its chats' last hook on this machine's session board and its commits, kept in UTC and shown in local time; a team is active if it acted in the last 5 minutes. Early stages recorded with a single closed entry use it as their opening too.
Why: The hooks already update the board on every action; commits are the only trace of teams on other machines.
