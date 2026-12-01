---
type: decision
id: 2026-11-30-desktop-4uf2dqm-directory-store
status: confirmed
stage: STAGE_00
affects:
  - src/organized_work/build.py
supersedes: 
---
The graph is a Relate directory store (.ow/graph), never a single .rl file.
Why: with a writer open, a .rl file refuses every other process, even readers; a directory store lets hooks read with --read-only=live while the server writes.
