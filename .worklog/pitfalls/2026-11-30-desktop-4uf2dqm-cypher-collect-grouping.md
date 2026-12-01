---
type: pitfall
id: 2026-11-30-desktop-4uf2dqm-cypher-collect-grouping
status: confirmed
stage: STAGE_03A
affects:
  - src/bitabu/queries.py
supersedes: 
---
Relate rejects `WITH [f] + collect(x)` (AmbiguousAggregationExpression): carry the variable as a grouping key first, `WITH f, collect(x) AS xs`, then use `[f] + xs`.
