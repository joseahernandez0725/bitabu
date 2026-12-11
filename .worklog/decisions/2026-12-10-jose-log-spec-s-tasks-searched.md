---
type: decision
id: 2026-12-10-jose-log-spec-s-tasks-searched
status: confirmed
stage: STAGE_29
affects:
  - src/bitabu/worklog.py
  - src/bitabu/queries.py
supersedes: 
---
The log and the spec's tasks are searched with Relate full-text indexes, not embeddings: BitaBu calls no AI model.
Why: it stays local, repeatable and free, and Relate's SEARCH clause answers inside the same Cypher as the rest
