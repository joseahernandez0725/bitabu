---
type: decision
id: 2026-12-01-desktop-4uf2dqm-stop-once-then-allow
status: confirmed
stage: STAGE_04A
affects:
  - src/bitabu/hooks.py
  - src/bitabu/coord.py
supersedes: 2026-12-01-desktop-4uf2dqm-warn-not-lock
---
A held file stops the other chat's edit once (deny, with the reason for the agent and a message for the person); the same edit made again within 10 minutes goes through. It never prevents editing.
Why: In a real two-chat test the first version answered 'ask', and in auto permission mode Claude Code resolved it silently: nobody saw the warning. A one-time stop reaches the agent in every permission mode, and the retry keeps it a warning, not a lock.
