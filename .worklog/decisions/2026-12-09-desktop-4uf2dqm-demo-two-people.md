---
type: decision
id: 2026-12-09-desktop-4uf2dqm-demo-two-people
status: confirmed
stage: STAGE_19
affects:
  - src/bitabu/demo.py
  - src/bitabu/view_data.py
  - scripts/schema_svg.py
  - docs/img/schema.svg
supersedes: 
---
The demo has two invented people on two machines, last in its history so no commit id the README shows changes: Demo Author (demo-laptop) hands the receipts over to Sam Rivera (sam-desktop), who opens and closes STAGE_02B with a pitfall on src/receipts.py, so STAGE_02 stays the one open stage. In the view an author seen without a machine is the team with that author's known machine. docs/img/schema.svg is written by scripts/schema_svg.py, and a test checks it draws every relationship type and label of the demo's graph.
Why: Several people on their own computers is one of the five needs; the demo now shows it in the view, in context_for and in the log, and the schema diagram shows what Relate writes and what BitaBu adds without anything made up.
