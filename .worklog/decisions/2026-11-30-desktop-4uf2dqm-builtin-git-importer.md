---
type: decision
id: 2026-11-30-desktop-4uf2dqm-builtin-git-importer
status: confirmed
stage: STAGE_01
affects:
  - src/organized_work/gitimport.py
supersedes: 
---
A built-in git importer writes exactly git-to-graph's schema; the official extension is used where it exists (macOS/Linux).
Why: the extensions do not ship for Windows, and working on Linux and Windows with the same graph is part of the product.
