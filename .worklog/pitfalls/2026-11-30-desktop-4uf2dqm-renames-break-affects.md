---
type: pitfall
id: 2026-11-30-desktop-4uf2dqm-renames-break-affects
status: confirmed
stage: STAGE_02
affects:
  - .worklog/README.md
  - src/bitabu/queries.py
supersedes:
---
Entries are never edited, so a renamed file leaves old `affects` paths behind (the move to src/bitabu/ broke 16). The log verifier must resolve them through git's rename detection (`git log -M --name-status`), and the graph should link old and new paths, or `context_for` loses the history from before the rename.
