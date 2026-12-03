---
type: pitfall
id: 2026-12-02-desktop-4uf2dqm-shared-material
status: confirmed
stage: STAGE_05I
affects:
  - src/bitabu/graph_html.py
supersedes: 
---
3d-force-graph shares one material per colour and hands it back to a node or link when the graph updates; shading that writes into it paints every node with the last value. The view takes a fresh copy whenever the object's material is not the one it copied last.
