---
type: decision
id: 2026-12-09-jose-brief-changes
status: confirmed
stage: STAGE_12
affects:
  - src/bitabu/brief.py
  - src/bitabu/coord.py
  - src/bitabu/demo.py
supersedes: 
---
The brief foresees clashes: it lists the files that usually change with the task's files (CO_CHANGED twice or more, no Markdown or text, commits of more than 50 files not counted) and which chat holds any of them; they are kept with the chat on the board, so bitabu claims compares them without opening the graph. A warning, never a stop. The demo gets one last commit where receipts.py and report.py change together a second time, so its two open tasks foresee each other; last in the history, no commit id in the README changes.
Why: CO_CHANGED was used only by context_for; parallel work, the part that used the graph least, now uses Relate to see a clash coming before two chats meet in one file. In a young repository the counts are few and noisy, so the count is shown for the person to judge.
