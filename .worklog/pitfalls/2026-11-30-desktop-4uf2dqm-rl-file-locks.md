---
type: pitfall
id: 2026-11-30-desktop-4uf2dqm-rl-file-locks
status: confirmed
stage: STAGE_00
affects:
  - src/organized_work/build.py
supersedes: 
---
A .rl store with a writer open returns exit 5 'storage locked' to every other process, readers included. Use a directory store.
