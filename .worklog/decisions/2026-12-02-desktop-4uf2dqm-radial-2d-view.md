---
type: decision
id: 2026-12-02-desktop-4uf2dqm-radial-2d-view
status: confirmed
stage: STAGE_05I
affects:
  - src/bitabu/graph_html.py
supersedes: 2026-12-02-desktop-4uf2dqm-tree-2d-view
---
The 2D button is a top view: the project in the centre and a ring per level around it (teams, stages, tasks). Every task gets its own angle and a parent sits at the middle of its children, so links stay short and do not cross the map; a task of several stages hangs from its latest stage, next to the stage before, and is linked to each of its stages. Faint circles mark the rings; names are short in 2D and full in the tooltip and the panel.
Why: The flat tree of 05H read well but did not feel like a map of the project; a top view with the project in the centre, compared again with captures on invented data with shared tasks and on this repository's 15 stages, was the one the user chose once tasks sat on their own ring.
