---
type: decision
id: 2026-12-01-desktop-4uf2dqm-code-fills-checks
status: confirmed
stage: STAGE_03B
affects:
  - src/bitabu/writer.py
supersedes: 
---
The code fills in id, date, machine, open stage and folder, and checks affects (following renames) and supersedes before writing; a refused proposal writes nothing.
Why: Agents write the reason, not the bookkeeping; a broken entry never reaches the log.
