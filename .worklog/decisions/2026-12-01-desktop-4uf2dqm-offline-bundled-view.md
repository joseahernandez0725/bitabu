---
type: decision
id: 2026-12-01-desktop-4uf2dqm-offline-bundled-view
status: confirmed
stage: STAGE_05G
affects:
  - src/bitabu/graph_html.py
  - src/bitabu/vendor/three.min.js
  - pyproject.toml
supersedes: 
---
bitabu graph --html writes one read-only HTML file that inlines three.js 0.150.1, three-spritetext 1.8.2 and 3d-force-graph 1.73.4 (MIT, kept in src/bitabu/vendor with their licenses) and the data from view_data; no CDN, no network; graph.html#all opens everything with every name for screenshots and recordings.
Why: The finishing plan requires the view to work offline from a double click and never to change anything; the hash helps prepare the video shot.
