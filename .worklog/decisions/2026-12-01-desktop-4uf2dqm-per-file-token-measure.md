---
type: decision
id: 2026-12-01-desktop-4uf2dqm-per-file-token-measure
status: proposed
stage: STAGE_05A
affects:
  - src/bitabu/measure.py
supersedes: 
---
Tokens are measured per file, on the most changed files that still exist: instruction files plus every doc that mentions the file, against the context_for answer; characters / 4, with date and commit.
Why: Reading the whole repo is not what an agent does, so comparing against it would overstate the gain; the per-file comparison is what an agent reads before editing, and stays reproducible.
