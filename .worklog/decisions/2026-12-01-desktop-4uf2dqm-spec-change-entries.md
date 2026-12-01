---
type: decision
id: 2026-12-01-desktop-4uf2dqm-spec-change-entries
status: confirmed
stage: STAGE_03D
affects:
  - src/bitabu/spec_edit.py
supersedes: 
---
A proposed change to a spec is a log entry of type change that records the exact old and new wording; applying it edits the .md only if the old text is still there exactly once, otherwise it must be rejected and proposed again.
Why: The person approves precisely what will change, and a spec edited meanwhile is never overwritten.
