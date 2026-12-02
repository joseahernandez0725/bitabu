---
type: decision
id: 2026-12-02-desktop-4uf2dqm-tree-2d-view
status: confirmed
stage: STAGE_05H
affects:
  - src/bitabu/graph_html.py
supersedes: 
---
The 2D button shows a flat tree: one row per level (project, teams, stages, tasks), each stage's Commits a little lower; every task gets its own column and a parent sits above the middle of its children, so links do not cross. A task hangs from its latest stage, and its link to an earlier stage is a faint curve that lights up under the pointer; names are short (task key, Stage NN, team name) and the full name stays in the tooltip and the panel. Commits nodes are blue, so grey means only a done task.
Why: In the 2D front view links crossed the whole map and the long names of tasks on the same level overlapped; a radial top view (the project in the centre) was tried in three shapes and compared with captures, and the flat tree read best, also with the 15 stages of this repository. The grey Commits node looked like a done task.
