# STAGE_23 — Version 0.3.0: the plugin brings who knows a file, stale tasks by their own lines

Closed 2026-12-10 · machine `jose`.
This document is a snapshot and is not edited after closing. What is true today lives in `.worklog/`.

## What was done

Goal when it opened: Version 0.3.0: the plugin brings who knows a file, stale tasks by their own lines, and stages and teams in the graph

Stages 17 to 22 changed what the plugin runs (context_for says who knows a file, stale tasks are judged by their own lines, stages and teams are graph relations, the demo has two people) while plugin.json stayed at 0.2.0, so claude plugin update would have kept the old code, as it did on Windows before 0.2.0. Following the decision of STAGE_16, the version moves to 0.3.0 in plugin.json, pyproject and bitabu.__version__, which a test keeps equal. 135 tests pass and claude plugin validate passes. The six work branches already merged into main were deleted on GitHub.

## Carried to the next stage

For the submission: the counts in the README on the day (tests, log entries, stage documents), the repository's description on GitHub, the video and its link, the Devpost page and the submission tag.

## Files (3)

- `.claude-plugin/plugin.json`
- `pyproject.toml`
- `src/bitabu/__init__.py`

## Commits

- `e1cd686` Open stage 23: version 0.3.0, so claude plugin update brings the improvements of stages 17 to 22
- plus 1 uncommitted changes, to commit together with the closing entry
