---
type: decision
id: 2026-12-01-desktop-4uf2dqm-editing-holds-file
status: confirmed
stage: STAGE_04A
affects:
  - src/bitabu/coord.py
  - src/bitabu/hooks.py
supersedes: 
---
Editing a file makes the chat hold it ('editing'); a named claim replaces that, never the reverse; closing the chat or 30 minutes of silence releases everything.
Why: Agents forget to call claim; the hooks make holding automatic, and nothing stays held by a chat that is gone.
