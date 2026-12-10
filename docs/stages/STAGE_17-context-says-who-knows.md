# STAGE_17 — context_for says who knows a file: the people with the most commits on it

Closed 2026-12-09 · machine `desktop-4uf2dqm`.
This document is a snapshot and is not edited after closing. What is true today lives in `.worklog/`.

## What was done

Goal when it opened: context_for says who knows a file: the people with the most commits on it, and who wrote the pitfalls and decisions in force on it, from AUTHORED and TOUCHED in the graph

Improvement 7c of the plan for the submission, the first stage worked on Windows. `context_for` (and `bitabu context`) now ends with who knows the file: the three people with the most commits on it, counted from `AUTHORED` and `TOUCHED` and following the file's renames, with the date of their latest commit; names only, never an email. Each pitfall and decision in force says who wrote it: the author of the first commit that touched the entry's file in `.worklog/`. An entry not committed yet has no writer, so nothing is guessed. No new relations: the graph already had them. Three new tests, 121 in all. In the demo, payments.py shows the rounding pitfall written by Demo Author and Demo Author with 3 commits; in BitaBu's own repository every entry in force on `src/bitabu/hooks.py` names its writer.

## Decisions

- `2026-12-09-desktop-4uf2dqm-context-who-knows` — context_for says who knows a file: the three people with the most commits on it (AUTHORED to TOUCHED, following renames), by name and never by email, and who wrote each pitfall and decision in force (the author of the first commit that touched the entry's file); an entry not committed yet has no writer.

## Carried to the next stage

Next in the plan: stages and teams as relations in the graph (improvement 1), then the demo with a second person and the schema diagram (7b and 7a), stale tasks judged by their own lines (4) and a measurement anyone can repeat (5). With the second person in the demo, `Who knows it` lists two people.

## Files (5)

- `README.md`
- `src/bitabu/mcp_server.py`
- `src/bitabu/queries.py`
- `tests/test_demo.py`
- `tests/test_worklog.py`

## Commits

- `574c64b` Open stage 17: context_for says who knows a file, the people with the most commits on it and who wrote each pitfall and decision in force
- plus 3 uncommitted changes, to commit together with the closing entry
