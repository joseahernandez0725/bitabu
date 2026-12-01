---
type: pitfall
id: 2026-12-01-desktop-4uf2dqm-ask-invisible-auto-mode
status: confirmed
stage: STAGE_04A
affects:
  - src/bitabu/hooks.py
supersedes: 
---
A PreToolUse hook that answers 'ask' is resolved without anyone seeing it when the chat runs in auto or bypassPermissions mode; to make sure a warning is read, deny once with a reason (the agent reads it) and add a systemMessage (the person sees it).
