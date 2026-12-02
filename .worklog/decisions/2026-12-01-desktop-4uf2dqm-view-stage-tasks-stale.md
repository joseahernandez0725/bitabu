---
type: decision
id: 2026-12-01-desktop-4uf2dqm-view-stage-tasks-stale
status: confirmed
stage: STAGE_05G
affects:
  - src/bitabu/view_data.py
supersedes: 2026-12-01-desktop-4uf2dqm-view-stage-tasks-commits
---
A stage's tasks are those whose own lines a commit of the stage changed (REVISITED) and those a commit of the stage left stale; so the stale task of an open stage is visible when the view opens, with a second, lilac line to the stage it came from.
Why: Rendering the demo showed task 2 hidden under the closed stage 01, although a stage 02 commit made it stale; the plan wants the stale task red in the first seconds of the video.
