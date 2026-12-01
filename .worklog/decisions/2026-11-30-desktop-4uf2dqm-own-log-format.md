---
type: decision
id: 2026-11-30-desktop-4uf2dqm-own-log-format
status: confirmed
stage: STAGE_00
affects:
  - .worklog/README.md
supersedes: 
---
The log uses its own format: one Markdown file per entry with unique names, not Relate's Markdown mode.
Why: Relate's Markdown mode keeps index.md, log.md and manifest.json per store; two branches adding one entry each conflicted on all three in git.
