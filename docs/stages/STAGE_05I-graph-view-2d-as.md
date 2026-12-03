# STAGE_05I — Graph view: 2D as a top view with the project in the centre, and a …

Closed 2026-12-02 · machine `desktop-4uf2dqm`.
This document is a snapshot and is not edited after closing. What is true today lives in `.worklog/`.

## What was done

Goal when it opened: Graph view: 2D as a top view with the project in the centre, and a 2.5D carousel

The graph view now has three buttons, each for a different job. 3D stays as it was, for exploring. 2D became a top view: the project in the centre and a ring per level, every task on its own angle and each parent in the middle of its children, so the links stay short and no longer cross the map; a task of several stages sits next to its stages and keeps a line to each. The new 2.5D puts the stages around a cylinder that turns sideways like a carousel, seen almost from the front; what faces the camera is bright and the back fades almost away, so turning it brings one part into focus without the rest of the graph in the way. Each stage's Commits sits straight under its stage, below the tasks, with no line. Every shape was compared with captures on invented data (6 stages, 2 teams, tasks shared by several stages) and on this repository's 15 stages before it was kept. While testing, the focus did not follow the turn after the graph changed: the graph library hands back a material it shares between nodes of one colour, and the view now takes its own copy again each time.

## Decisions

- `2026-12-02-desktop-4uf2dqm-carousel-25d-view` — A 2.5D button shows the stages around a cylinder like a carousel: stages on one floor in order, their tasks on the floor below, each stage's Commits straight under it below the tasks with no line, the project above the axis and a single team on the axis (several teams above the middle of their stages). The camera turns only sideways, seen almost from the front; what faces the camera is bright and the back fades almost away (nodes, names and links), so turning brings one side into focus. The 3D view stays as it was.
- `2026-12-02-desktop-4uf2dqm-radial-2d-view` — The 2D button is a top view: the project in the centre and a ring per level around it (teams, stages, tasks). Every task gets its own angle and a parent sits at the middle of its children, so links stay short and do not cross the map; a task of several stages hangs from its latest stage, next to the stage before, and is linked to each of its stages. Faint circles mark the rings; names are short in 2D and full in the tooltip and the panel.

## Pitfalls

- `2026-12-02-desktop-4uf2dqm-shared-material` — 3d-force-graph shares one material per colour and hands it back to a node or link when the graph updates; shading that writes into it paints every node with the last value. The view takes a fresh copy whenever the object's material is not the one it copied last.

## Changed during the stage

- `2026-12-02-desktop-4uf2dqm-radial-2d-view` supersedes `2026-12-02-desktop-4uf2dqm-tree-2d-view`

## Carried to the next stage

The code items of the finishing plan are done. Small leftovers: the stale answer lists at most 3 files per task, and a stage title can capitalize a command name. Next: the About text and topics, renaming the repository to `bitabu`, then the video and the Devpost page.

## Commits

- none since the stage opened
- plus 2 uncommitted changes, to commit together with the closing entry
