# STAGE_20 — Stale tasks judged by their own lines

Closed 2026-12-09 · machine `desktop-4uf2dqm`.
This document is a snapshot and is not edited after closing. What is true today lives in `.worklog/`.

## What was done

Goal when it opened: Stale tasks judged by their own lines: bitabu build checks with git blame whether later commits changed the task's own lines or only other parts of its files, and bitabu stale and stale_tasks list the first group first

Improvement 4 of the plan for the submission. A stale task used to be reported the same whether a later commit rewrote the lines its work wrote or only touched another part of the same file. Now `bitabu build` runs `git blame` (ignoring spacing and lines moved inside the file) on each stale task-file pair and stores on IMPLEMENTED_IN how many lines are the task's own, how many of them changed later and how many other lines changed. A task's own lines are those written from the commit that created the task in tasks.md to the one that ticked it; that rule (B) was chosen by measuring it against the ticking commit alone (A): A misses the demo's stale task, whose code was written before the tick, and on ContentBu the two differ in 3 of 130 pairs, all in B's favour. `bitabu stale` and stale_tasks list four groups, most serious first, with a summary line; on ContentBu: 4 tasks with their own lines changed, 61 ticked in a commit shared with other tasks, 18 where only other parts changed, 2 spacing only. No task stops being reported, and a pair that cannot be judged stays in the first group. It adds about 9 s to ContentBu's build. 132 tests.

## Decisions

- `2026-12-09-desktop-4uf2dqm-stale-own-lines` — Stale tasks are judged by their own lines: bitabu build runs git blame (-w -M) on each stale task-file pair and stores own_lines, own_changed and other_changed on IMPLEMENTED_IN. A task's own lines are those written from the commit that created the task in tasks.md to the one that ticked it (rule B). bitabu stale and stale_tasks list four groups, most serious first: own lines changed; ticked in a commit shared with other tasks; only other parts changed; only spacing or order. A pair that cannot be judged stays in the first group, and no task stops being reported.

## Carried to the next stage

Next in the plan: a measurement anyone can repeat (improvement 5), then main is frozen for the video and the submission.

## Files (6)

- `README.md`
- `src/bitabu/build.py`
- `src/bitabu/mcp_server.py`
- `src/bitabu/ownlines.py`
- `src/bitabu/queries.py`
- `tests/test_ownlines.py`

## Commits

- `e4bda21` Open stage 20: stale tasks judged by their own lines with git blame, listed most serious first by bitabu stale and stale_tasks
- plus 3 uncommitted changes, to commit together with the closing entry
