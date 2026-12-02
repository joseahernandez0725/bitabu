---
type: pitfall
id: 2026-12-02-desktop-4uf2dqm-zoomtofit-lags
status: confirmed
stage: STAGE_05H
affects:
  - src/bitabu/graph_html.py
supersedes: 
---
3d-force-graph's zoomToFit measures the drawn objects, which can lag behind the node positions while the layout starts, and left the camera inside a node; the view now frames the camera from the nodes' own positions, level with the upright tree, with no tween.
