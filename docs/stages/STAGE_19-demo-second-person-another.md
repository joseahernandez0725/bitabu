# STAGE_19 — The demo with a second person on another machine and a hand-over, two teams in the view

Closed 2026-12-09 · machine `desktop-4uf2dqm`.
This document is a snapshot and is not edited after closing. What is true today lives in `.worklog/`.

## What was done

Goal when it opened: The demo with a second person on another machine and a hand-over, two teams in the view, and the schema diagram in Why a graph, checked against the demo's graph by a test

Improvements 7b and 7a of the plan for the submission. The demo now has two invented people on two machines, added last in its history so no commit id the README shows changes and `bitabu stale` prints the same block: Demo Author on demo-laptop hands the receipts over to Sam Rivera on sam-desktop, who opens STAGE_02B, records a pitfall on the receipts file, commits a layout change and closes the stage, so STAGE_02 stays the one open stage and the video's steps hold. The view shows two teams; a stage where another person committed names them with their known machine instead of a question mark, and context_for on the receipts file names both people and who wrote the pitfall. The README's screenshot was taken again from the real view of the new demo. The schema diagram (`docs/img/schema.svg`, written by `scripts/schema_svg.py`) shows in two colours what Relate's git-to-graph writes and what BitaBu adds, and a test checks it draws every relationship type and label of the demo's graph and nothing else. 125 tests.

## Decisions

- `2026-12-09-desktop-4uf2dqm-demo-two-people` — The demo has two invented people on two machines, last in its history so no commit id the README shows changes: Demo Author (demo-laptop) hands the receipts over to Sam Rivera (sam-desktop), who opens and closes STAGE_02B with a pitfall on src/receipts.py, so STAGE_02 stays the one open stage. In the view an author seen without a machine is the team with that author's known machine. docs/img/schema.svg is written by scripts/schema_svg.py, and a test checks it draws every relationship type and label of the demo's graph.

## Carried to the next stage

Next in the plan: stale tasks judged by their own lines (improvement 4), measured on the demo and ContentBu before choosing between the two rules, then a measurement anyone can repeat (5).

## Files (9)

- `README.md`
- `docs/img/graph.png`
- `docs/img/schema.svg`
- `scripts/schema_svg.py`
- `src/bitabu/demo.py`
- `src/bitabu/view_data.py`
- `tests/test_demo.py`
- `tests/test_graph_html.py`
- `tests/test_readme_queries.py`

## Commits

- `d76741e` Open stage 19: the demo with a second person on another machine and a hand-over, two teams in the view, and the schema diagram checked against the demo's graph
- plus 3 uncommitted changes, to commit together with the closing entry
