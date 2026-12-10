# STAGE_12 — The brief foresees clashes: files that usually change with the task's files

Closed 2026-12-09 · machine `jose`.
This document is a snapshot and is not edited after closing. What is true today lives in `.worklog/`.

## What was done

Goal when it opened: The brief foresees clashes: files that usually change with the task's files, and which chat holds any of them

Improvement 3 of the plan for the submission. CO_CHANGED was used only by context_for; now the brief of a task lists the files that usually change with the task's files, with how many commits they changed together (twice or more, no Markdown or text, commits of more than 50 files not counted), and says which chat holds any of them. They are kept with the chat on the board, so bitabu claims shows the clash too without opening the graph. A warning, never a stop: in a young repository the counts are few and noisy, and the person judges. The demo had no pair of code files changed together twice, so it gets one last commit where the receipts and the daily report change together a second time; the two open tasks now foresee each other, and no commit id or stale output in the README changes. Four new tests, 109 in all; tried from the shell in a fresh demo with two chats on checkout/3 and checkout/5.

## Decisions

- `2026-12-09-jose-brief-changes` — The brief foresees clashes: it lists the files that usually change with the task's files (CO_CHANGED twice or more, no Markdown or text, commits of more than 50 files not counted) and which chat holds any of them; they are kept with the chat on the board, so bitabu claims compares them without opening the graph. A warning, never a stop. The demo gets one last commit where receipts.py and report.py change together a second time, so its two open tasks foresee each other; last in the history, no commit id in the README changes.

## Carried to the next stage

Next in the plan: since_last_sync repeats a chat's start summary (improvement 8), then the README for the submission and the video. A real two-chat run of this brief is left for the video rehearsal.

## Files (7)

- `README.md`
- `src/bitabu/brief.py`
- `src/bitabu/coord.py`
- `src/bitabu/demo.py`
- `tests/test_brief.py`
- `tests/test_demo.py`
- `tests/test_graph_html.py`

## Commits

- `4635fe0` Open stage 12: the brief foresees clashes, with the files that usually change with the task's files and which chat holds them; the demo gets one last commit that couples receipts and report
- plus 2 uncommitted changes, to commit together with the closing entry
