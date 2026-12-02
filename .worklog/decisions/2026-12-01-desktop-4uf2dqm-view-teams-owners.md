---
type: decision
id: 2026-12-01-desktop-4uf2dqm-view-teams-owners
status: confirmed
stage: STAGE_05G
affects:
  - src/bitabu/view_data.py
supersedes: 
---
In the graph view a team is git author + machine; a stage's owner is the team that opened it (machine from the stage entry's id, which is split at 'stage-<nn>' because an id alone is ambiguous; author from the commit that added the entry). Other teams of a stage are the other authors of its commits, with an unknown machine, since git does not record machines.
Why: The finishing plan asks for teams and stage owners and forbids the view from inventing data; these are the only sources that exist.
