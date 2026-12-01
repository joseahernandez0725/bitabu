---
type: decision
id: 2026-11-30-desktop-4uf2dqm-snapshots-not-stale
status: confirmed
stage: STAGE_03A
affects:
  - src/bitabu/specs.py
  - src/bitabu/queries.py
supersedes: 
---
Log entries and stage documents are never reported by stale_docs; they are judged by supersedes instead (`bitabu log check` warns when a doc cites a superseded entry).
Why: both are snapshots that are never edited, so 'the code changed after it' is always true and says nothing.
