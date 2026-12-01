---
type: decision
id: 2026-11-30-desktop-4uf2dqm-log-command-alias
status: confirmed
stage: STAGE_03A
affects:
  - src/bitabu/cli.py
supersedes: 
---
The log commands are `bitabu log …`, with `bitabu bitacora …` as an alias; `bitacora` is not installed as a top-level command.
Why: the owner's choice; English stays the main interface, the Spanish word keeps the name's story, and a top-level `bitacora` could clash with the PyPI package of the same name.
