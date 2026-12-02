---
type: pitfall
id: 2026-12-01-desktop-4uf2dqm-trackball-mouse-buttons
status: confirmed
stage: STAGE_05G
affects:
  - src/bitabu/graph_html.py
supersedes: 
---
In 3d-force-graph's default TrackballControls, mouseButtons values are compared with event.button (LEFT/MIDDLE/RIGHT pick rotate/zoom/pan by button number), so setting MIDDLE and RIGHT to 2 made the right button zoom and the wheel button do nothing. Use controlType 'orbit', where mouseButtons map buttons to THREE.MOUSE actions; and test the wheel with a real scroll, since a synthetic WheelEvent does not zoom.
