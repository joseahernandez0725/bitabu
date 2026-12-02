---
type: decision
id: 2026-12-01-desktop-4uf2dqm-warnings-only-fixable
status: confirmed
stage: STAGE_05E
affects:
  - src/bitabu/worklog.py
  - src/bitabu/cli.py
supersedes: 
---
bitabu log check warns only about what a person can fix. A path git saw renamed, and a citation in a closed stage snapshot of an entry superseded after it closed, are notes: summarised in one line, listed with --verbose, and log list shows each old path with its current one. Entries are never rewritten.
Why: The owner chose to keep entries immutable rather than rewrite old affects paths; a warning that can never be resolved is noise, and the finishing plan asks for a log check without warnings on this repository.
