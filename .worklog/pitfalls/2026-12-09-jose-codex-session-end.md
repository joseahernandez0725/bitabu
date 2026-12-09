---
type: pitfall
id: 2026-12-09-jose-codex-session-end
status: confirmed
stage: STAGE_09
affects:
  - src/bitabu/hooks.py
supersedes: 
---
Codex keeps its chats in a background server (codex app-server): SessionEnd runs about a minute after you leave, with /quit or by closing the window, and it clamps a SessionEnd hook timeout to 3 s. A Codex chat also opens its session, and runs SessionStart, only with its first message.
