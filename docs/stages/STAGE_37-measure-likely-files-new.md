# STAGE_37 — measure the likely files of a new task on a public repository, against the most changed files

Closed 2026-12-10 · machine `jose`.
This document is a snapshot and is not edited after closing. What is true today lives in `.worklog/`.

## What was done

Goal when it opened: measure the likely files of a new task on a public repository, against the most changed files

STAGE_30 added the likely files of a task that names no file, without a measurement. `scripts/measure_routes.py` replays the history of facka/tomation at `563c2fe` (the repository and commit of the 2026-12-09 measurement): for each of the 413 done tasks with code routes, it takes the task's words with every path and file name removed, asks `similar_files` for 10 files counting only tasks done before its completion commit, and scores the share of the task's code routes among them against a baseline of the 10 files changed most before that commit. Result: 50.0% against 33.0% (at least one right: 59.8% against 40.9%); 46.3% when only other specs' tasks count; with 5 files, 42.7% against 20.2%. The advantage holds in both halves of the history. The report, its limits (today's text, one repository, BitaBu's own routes rule, words not meaning) and every task's result are in `docs/measurements/`; Results in the README has one paragraph. A test keeps file names out of the words. Done on a branch: `main` stays as submitted until the announcement of 17 December.

## Carried to the next stage

Merge after 17 December. A second repository would show whether the numbers hold elsewhere.

## Commits

- none since the stage opened
- plus 7 uncommitted changes, to commit together with the closing entry
