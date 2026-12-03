---
type: decision
id: 2026-12-02-desktop-4uf2dqm-carousel-25d-view
status: confirmed
stage: STAGE_05I
affects:
  - src/bitabu/graph_html.py
supersedes: 
---
A 2.5D button shows the stages around a cylinder like a carousel: stages on one floor in order, their tasks on the floor below, each stage's Commits straight under it below the tasks with no line, the project above the axis and a single team on the axis (several teams above the middle of their stages). The camera turns only sideways, seen almost from the front; what faces the camera is bright and the back fades almost away (nodes, names and links), so turning brings one side into focus. The 3D view stays as it was.
Why: 3D is good for exploring but noisy for reading one part; the user wanted a view that focuses on what is in front without the rest of the graph in the way, and the Commits line added a link that carried no information.
