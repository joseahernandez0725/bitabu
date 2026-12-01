---
type: decision
id: 2026-12-01-desktop-4uf2dqm-warn-not-lock
status: proposed
stage: STAGE_04A
affects:
  - src/bitabu/hooks.py
supersedes: 
---
A held file triggers a warning, not a lock: the pre-edit hook answers ask, so the person decides; it never denies.
Why: The plan says a claim is an aviso, not a candado; only the person knows whether two chats may touch the same file.
