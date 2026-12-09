---
type: decision
id: 2026-12-06-jose-task-brief
status: confirmed
stage: STAGE_08
affects:
  - src/bitabu/brief.py
  - src/bitabu/coord.py
  - src/bitabu/hooks.py
supersedes: 
---
A chat takes a spec task by its key (bitabu claim checkout/2, MCP claim): BitaBu derives the brief from the graph and the spec (routes from MENTIONS and IMPLEMENTED_IN, requirements, verification command, pitfalls and decisions), and an edit outside what the chat took is stopped once, like a conflict.
Why: Ideas taken from Google Antigravity's /swarm (the worker's brief) and C://GHOST Brain (allowed paths, a verification command), without a coordinator or any AI call: the brief is derived, so it cannot drift from the spec.
