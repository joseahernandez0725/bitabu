---
type: pitfall
id: 2026-12-01-desktop-4uf2dqm-powershell-backtick-escapes
status: confirmed
stage: STAGE_05A
affects:
  - docs/measurements/2026-12-01-contentbu-empirical.md
supersedes: 
---
PowerShell here-strings expand backtick escapes: a backtick before a letter (as in a Markdown code span like a commit sha starting with a) becomes a control character and the text silently changes. Write Markdown files with the file tools, not PowerShell strings.
