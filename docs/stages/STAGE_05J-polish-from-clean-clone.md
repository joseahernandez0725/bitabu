# STAGE_05J — Polish from a clean-clone run: help text, output encoding, stage titles and commits

Closed 2026-12-02 · machine `desktop-4uf2dqm`.
This document is a snapshot and is not edited after closing. What is true today lives in `.worklog/`.


## What was done

Goal when it opened: Polish from a clean-clone run: help text, output encoding, stage titles and commits, stale lists every file

The repository was cloned from GitHub into an empty folder and installed in a fresh virtual environment, then every command of the README's "Try it in 2 minutes" and the three Cypher queries of "Why a graph" were run as written: all of them worked and printed what the README shows, the history has no secrets, and `bitabu log check` has no warnings. The run found small things a judge would notice, fixed here. `bitabu graph --help` said "3D view" (it now names 3D, 2.5D and 2D); `release` said "1 claims"; the README and the demo said only the demo's payments doc was stale, while `stale --docs` also lists the checkout design spec. On Windows, output sent to a pipe or a file is written in the ANSI code page and Git Bash or PowerShell read it in another one, so "—" came out garbled; when the output is not UTF-8 the commands now write "-", "..." and "->" instead (the JSON of `mcp`, `hook` and `query` is left as it is). Two leftovers from earlier stages are done too: the stale answer lists up to 10 files per task or doc instead of 3, and a stage title keeps the goal as written (no capital forced on a command name) and is cut where a clause ends only past 100 characters. Finally `bitabu stage close` counts the opening's commit when it also carries the stage's first work; in 05I that left the document with no commits and no files.

## Carried to the next stage

Not tried yet in a clean install: connecting an agent over MCP with the hooks (`bitabu hooks`, `bitabu mcp`). The `submission-relate` tag goes on the last commit, when the entry is sent. Then the video and the Devpost page.

## Files (9)

- `README.md`
- `src/bitabu/cli.py`
- `src/bitabu/demo.py`
- `src/bitabu/mcp_server.py`
- `src/bitabu/queries.py`
- `src/bitabu/stages.py`
- `tests/test_coord.py`
- `tests/test_output.py`
- `tests/test_stages.py`

## Commits

- `164f6d4` Polish from a clean-clone run: help text for the three views, claim plural, demo wording, plain output on non-UTF-8 pipes, stage titles kept as written, opening commit counted, up to 10 stale files
- plus 2 uncommitted changes, to commit together with the closing entry
