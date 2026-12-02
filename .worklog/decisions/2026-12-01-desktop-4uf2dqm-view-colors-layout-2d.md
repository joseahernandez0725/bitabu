---
type: decision
id: 2026-12-01-desktop-4uf2dqm-view-colors-layout-2d
status: confirmed
stage: STAGE_05G
affects:
  - src/bitabu/graph_html.py
  - docs/img/graph.png
supersedes: 
---
In the graph view teams are amber (#F4B400 when active, a darker amber when idle) so they do not look like open tasks (green); each stage's Commits node sits straight below its stage, half a level under the tasks; 2D flattens the nodes onto one plane, looks from the front and turns rotation off.
Why: The owner's review of the view: green teams were confused with open tasks, the Commits node should read as part of its stage, and the 2D button did nothing visible.
