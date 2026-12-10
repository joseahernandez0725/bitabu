---
type: decision
id: 2026-12-09-jose-pitfalls-stop-edit
status: confirmed
stage: STAGE_11
affects:
  - src/bitabu/hooks.py
  - src/bitabu/coord.py
supersedes: 
---
The first time a chat edits a file with pitfalls or decisions in force (not superseded, confirmed or proposed, following renames), the edit stops once and the reason lists them, together with any other reason to stop (the file is held, or outside the task) in one stop; the agent reads them and makes the edit again, with no person to ask. Shown once per chat and file, for the whole chat, kept in the chat's session on the board; the hook reads the log, never the graph.
Why: Pitfalls reached the agent only if it obeyed the start message and called context_for; now the promise holds on every edit. A pitfall does not change within a chat, so the 10-minute window of the held-file warning would only repeat it.
