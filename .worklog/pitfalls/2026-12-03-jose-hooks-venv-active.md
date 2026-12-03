---
type: pitfall
id: 2026-12-03-jose-hooks-venv-active
status: confirmed
stage: STAGE_05L
affects:
  - src/bitabu/hooks.py
supersedes: 
---
bitabu hooks install run with the virtual environment active wrote a bare `bitabu`: the shell found it only because of the activation, so a Claude Code chat started later found nothing and the hooks did nothing, quietly (Linux, real two-chat test). An active venv now counts as not on PATH, and the full path is written.
