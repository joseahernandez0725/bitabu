---
type: pitfall
id: 2026-11-30-desktop-4uf2dqm-crlf-line-endings
status: confirmed
stage: STAGE_00
affects:
  - .gitattributes
supersedes: 
---
Git on Windows rewrites LF to CRLF in Markdown unless told otherwise; .gitattributes forces LF so Linux and Windows produce the same bytes.
