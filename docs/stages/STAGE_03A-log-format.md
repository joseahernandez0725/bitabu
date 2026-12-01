# STAGE_03A — Reading and verifying the log

Closed 2026-11-30 · machine `desktop-4uf2dqm` (Windows 10) · Relate v1.4.0.
This document is a snapshot and is not edited after closing. What is true today lives in `.worklog/`.

## What was done

The log (`.worklog/`) became part of the product: BitaBu reads it, verifies it, and loads it into the same graph as the
code, so the pitfalls and decisions about a file reach the agent exactly when it is about to touch that file. Because
entries are never edited, renames are followed instead of rewritten.

## Commands

| Command | What |
|---|---|
| `bitabu log check` (alias `bitabu bitacora check`) | ids, types, states, folders, stage names, `affects` paths (following git renames), `supersedes` links, proposed entries left in closed stages, docs citing superseded entries, CRLF; exit 1 on errors |
| `bitabu log list` | Entries in force, filtered by `--type` and `--stage` (`--all` adds superseded ones) |

## Graph

- `(:Entry:Decision|Pitfall|Stage|Handover)` with `status`, `stage`, `current`; `AFFECTS` (to the file's path today,
  keeping `written_as`), `SUPERSEDES`, `RECORDED_IN`.
- `(:File)-[:RENAMED_TO]->(:File)` for every rename git saw.
- `context_for` now starts with *Pitfalls (read before editing)* and *Decisions in force*, and gathers commits from
  every former name of the file.

## Results on BitaBu's own repository

- `bitabu log check`: 35 entries, 0 errors. The 16 `affects` paths broken by the move to `src/bitabu/` resolve through
  git's rename detection.
- It found a real case of the warning the plan asked for: `docs/stages/STAGE_01-derived-graph.md` cites
  `mit-license` and `working-name-ow`, both superseded. The document stays as it is (snapshots are not edited); the
  warning is the point.
- `bitabu context src/bitabu/queries.py` shows its 2 pitfalls and 2 decisions, written when the file lived in
  `src/organized_work/`, and its history went from 1 commit to 3.
- Tests: 23 of 23 (10 new, on an invented repo with a rename, a broken entry, a superseded decision, a proposed entry
  in a closed stage and a doc citing a superseded entry).

## Decisions (all confirmed)

- `2026-11-30-desktop-4uf2dqm-log-command-alias`
- `2026-11-30-desktop-4uf2dqm-follow-renames`
- `2026-11-30-desktop-4uf2dqm-log-in-context`
- `2026-11-30-desktop-4uf2dqm-snapshots-not-stale`

## Pitfalls

- `2026-11-30-desktop-4uf2dqm-cypher-collect-grouping`

## Carried to the next stage

- STAGE_03B: `propose_decision` (MCP and CLI) writing a new entry as `proposed`, verified by the same checks, and a
  way for the person to confirm it.
- `stale_tasks` and the task links do not follow renames yet (only `context_for`'s commits and `affects` do).

## Commits

`8ea32b6` and the closing commit. Committed locally; the owner pushes.
