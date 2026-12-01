---
type: decision
id: 2026-11-30-desktop-4uf2dqm-follow-renames
status: confirmed
stage: STAGE_03A
affects:
  - src/bitabu/worklog.py
  - src/bitabu/queries.py
supersedes: 
---
Renames are followed, never rewritten: `affects` paths resolve through git's rename detection, the graph links (:File)-[:RENAMED_TO]->(:File), and context_for gathers commits from every former name.
Why: entries are immutable; on BitaBu's own repo the move to src/bitabu/ would otherwise have broken 16 paths and cut the history of every file to one commit.
