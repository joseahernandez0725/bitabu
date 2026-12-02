---
type: pitfall
id: 2026-12-01-desktop-4uf2dqm-windows-files-paths-locks
status: confirmed
stage: STAGE_05C
affects:
  - src/bitabu/demo.py
  - src/bitabu/coord.py
supersedes: 
---
On Windows, git's object files are read-only (rmtree needs a chmod retry), the working folder can be in short form (C:\Users\JOSALE~1) so paths must be compared resolved, and os.open(O_EXCL) on a lock being deleted raises PermissionError, not FileExistsError. All three showed up while testing bitabu demo.
