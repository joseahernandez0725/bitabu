# STAGE_38 — version 0.4.0, so claude plugin update brings the improvements of stages 28 to 37

Closed 2026-12-10 · machine `desktop-4uf2dqm`.
This document is a snapshot and is not edited after closing. What is true today lives in `.worklog/`.

## What was done

Goal when it opened: version 0.4.0, so claude plugin update brings the improvements of stages 28 to 37

Stages 28 to 37 changed what the plugin runs — `free_tasks` and `search_log` as new MCP tools (14 now), routes for a new task, the comment on each pull request, re-running the checks of stale tasks, the team's rules in Cypher, the files only one person knows — while plugin.json stayed at 0.3.0, so `claude plugin update` would have kept the old code. Following the decision of STAGE_16, the version moves to 0.4.0 in plugin.json, pyproject and `bitabu.__version__`, which test_plugin keeps equal. 170 tests pass on Windows and `claude plugin validate .` passes, with its known warning that claude.ai refuses a plugin with files in `bin/` (Claude Code loads it). On this machine `python -m unittest tests.test_plugin` fails to import its sibling `test_build`: the tests are meant to run with `discover -s tests`, where they pass.

## Carried to the next stage

After the merge: update the plugin on this machine and check that its MCP server lists 14 tools, among them free_tasks and search_log. Then a real Claude Code chat on a copy of the demo that uses free_tasks and search_log (the next stage), and moving the submission tag to the last commit of main.

## Commits

- none since the stage opened
- plus 4 uncommitted changes, to commit together with the closing entry
