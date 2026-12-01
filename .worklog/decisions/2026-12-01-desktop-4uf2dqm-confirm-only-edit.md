---
type: decision
id: 2026-12-01-desktop-4uf2dqm-confirm-only-edit
status: confirmed
stage: STAGE_03B
affects:
  - src/bitabu/writer.py
supersedes: 
---
Confirming is the only edit an entry ever gets (status proposed to confirmed); a change of mind is a new entry with supersedes, and only the entry in force can be superseded.
Why: Keeps entries immutable and the history readable, while letting a person approve without rewriting anything.
