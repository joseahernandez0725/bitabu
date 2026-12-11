---
type: decision
id: 2026-12-10-jose-team-rules-live-bitabu-rules
status: confirmed
stage: STAGE_33
affects:
  - src/bitabu/rules.py
  - src/bitabu/brief.py
supersedes: 
---
Team rules live in .bitabu-rules/ as Cypher that should return nothing; they run read-only and warn in verify, never fail it.
Why: a team can write down what it agreed on without touching BitaBu's code, and a read-only graph keeps a rule from writing
