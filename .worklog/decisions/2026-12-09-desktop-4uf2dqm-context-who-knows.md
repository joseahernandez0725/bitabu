---
type: decision
id: 2026-12-09-desktop-4uf2dqm-context-who-knows
status: confirmed
stage: STAGE_17
affects:
  - src/bitabu/queries.py
  - src/bitabu/mcp_server.py
supersedes: 
---
context_for says who knows a file: the three people with the most commits on it (AUTHORED to TOUCHED, following renames), by name and never by email, and who wrote each pitfall and decision in force (the author of the first commit that touched the entry's file); an entry not committed yet has no writer.
Why: Before editing, an agent or a person can ask the one who knows the file, and see whose pitfall or decision they are about to meet; it comes from relations the graph already has, with no new ones.
