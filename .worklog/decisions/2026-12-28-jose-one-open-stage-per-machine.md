---
type: decision
id: 2026-12-28-jose-one-open-stage-per-machine
status: confirmed
stage: STAGE_44
affects:
  - src/bitabu/stages.py
  - src/bitabu/writer.py
  - src/bitabu/sync.py
supersedes: 2026-12-01-desktop-4uf2dqm-one-open-stage
---
Each machine has at most one stage open at a time: another machine's open stage does not block opening one, and new entries go to this machine's stage (or, when it has none, to the most recent one open elsewhere). A stage still does not close while it has proposed entries or the log has errors, and the closing entry supersedes the opening one.
Why: With one open stage per repository, a stage opened on one machine and merged into main stopped the other machine from starting any work, and closing it was not its call (CoordiBu, STAGE_07 and STAGE_09).
