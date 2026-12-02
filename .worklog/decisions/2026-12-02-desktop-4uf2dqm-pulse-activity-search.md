---
type: decision
id: 2026-12-02-desktop-4uf2dqm-pulse-activity-search
status: confirmed
stage: STAGE_05H
affects:
  - src/bitabu/graph_html.py
  - src/bitabu/view_data.py
supersedes: 
---
A claimed task gets a ring that pulses while the holding chat acted in the last 5 minutes and stays still (dimmer) when it is idle; the pulse adds to the task's color, never replaces it. Teams show their last activity as 'x min ago (time)' in local time, and search opens a task's or stage's branches and flies the camera to it.
Why: The plan's 6B: who is working on what must be visible at a glance in the video's two-chat scene.
