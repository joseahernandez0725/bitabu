---
type: decision
id: 2026-12-01-desktop-4uf2dqm-deterministic-demo
status: confirmed
stage: STAGE_05C
affects:
  - src/bitabu/demo.py
  - README.md
supersedes: 
---
bitabu demo builds an invented bakery repository with fixed dates and a fixed author, so the README's sample output and commit ids are the same on every machine; it refuses an existing folder, and --force deletes only a folder it created (marker file).
Why: Judges need the three pillars in two minutes without the private sample repo, and a demo command must never delete a folder it did not create.
