---
type: decision
id: 2026-12-10-jose-live-board-enters-cypher-as
status: confirmed
stage: STAGE_28
affects:
  - src/bitabu/coord.py
  - src/bitabu/queries.py
supersedes: 
---
The live board enters Cypher as a parameter and stays a file; nothing of the board is written to the graph.
Why: many short hooks write the board at once and a Relate store admits one writer; as a parameter, one query still joins the chats working now with the history
