---
type: decision
id: 2026-12-01-desktop-4uf2dqm-sync-light-hook
status: confirmed
stage: STAGE_05A
affects:
  - src/bitabu/sync.py
  - src/bitabu/hooks.py
supersedes: 
---
since_last_sync reads only git and the log (no graph query), runs in the session-start hook, keeps its 'since' per machine in the git common dir, and only reports when the graph is behind: the hook never pulls or builds.
Why: The hook has a 10-second budget and building the sample repo takes about 16 s; pulling or rebuilding is the person's call.
