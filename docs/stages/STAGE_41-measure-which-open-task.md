# STAGE_41 — measure which open task to take next, with and without BitaBu, on a public repository

Closed 2026-12-10 · machine `desktop-4uf2dqm`.
This document is a snapshot and is not edited after closing. What is true today lives in `.worklog/`.

## What was done

Goal when it opened: measure which open task to take next, with and without BitaBu, on a public repository

A new question for `scripts/measure_agents.py`, `pick-task`: "which open task would you take next", asked in 5 fresh Claude Code chats on each of the two copies of facka/tomation at `563c2fe`, one with BitaBu 0.4.0 and one without. All 10 chats named a task that is really open. With BitaBu, every chat called `free_tasks` once and used 54% fewer input tokens over the whole chat (median 228,086 against 499,360), half the cost and 41% less time (35 s against 59 s); turns were 14 against 18 with overlapping ranges. Setup, the table, every run's data and the limits are in `docs/measurements/2026-12-10-pick-task-tomation/`. It is kept out of the README and the submission texts: the headline measurement of 2026-12-09 already tells the same story with a harder question, and this one does not test what is particular to `free_tasks` (no other chat was working in either copy).

## Carried to the next stage

`free_tasks` has no spec filter and shows the first 20 of a large repository's open tasks (490 here); a filter by spec, and a run with another chat holding files, would measure what is particular to it. Not before the submission deadline: the submission tag stays where it is.

## Commits

- none since the stage opened
- plus 3 uncommitted changes, to commit together with the closing entry
