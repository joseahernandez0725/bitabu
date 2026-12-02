---
type: decision
id: 2026-12-02-desktop-4uf2dqm-serve-live-view
status: confirmed
stage: STAGE_05H
affects:
  - src/bitabu/graph_html.py
  - src/bitabu/cli.py
supersedes: 
---
bitabu graph --serve answers the page and data.json on 127.0.0.1 only; it reads the session board on every request and rebuilds the graph only when HEAD changes (one rebuild at a time, readers wait); the page polls data.json every 5 s, keeps node positions, and shows what changed in a short notice. Read-only: it serves GET and nothing else.
Why: The finishing plan's step 6B: live on this machine without rebuilding the graph every 5 seconds; other machines show up through git, which the README says.
