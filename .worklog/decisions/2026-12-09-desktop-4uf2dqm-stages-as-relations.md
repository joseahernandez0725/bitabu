---
type: decision
id: 2026-12-09-desktop-4uf2dqm-stages-as-relations
status: confirmed
stage: STAGE_18
affects:
  - src/bitabu/stagegraph.py
  - src/bitabu/view_data.py
  - src/bitabu/graph_html.py
  - src/bitabu/build.py
supersedes: 
---
Stages and teams are relations in the graph: bitabu build writes, with the definitions already in force, each stage's commits (Commit IN_STAGE the entry that opened it, in git's order), the tasks it revisited or left stale (Task IN_STAGE with the effect; Commit LEFT_STALE Task), the commit that added each entry (ADDED_IN), each entry's stage (PART_OF) and the machine in a stage entry's id (ON_MACHINE a Machine). The view reads stages, teams, commits and the log with Cypher; only the board of chats is read live. bitabu graph --serve rebuilds when HEAD moves or a log file changes.
Why: The README says every panel of the view is a graph query, and the 30-point criterion asks that Relate work as described; with the relations, a question about a stage or a team is one Cypher pattern, like the fourth query in Why a graph.
