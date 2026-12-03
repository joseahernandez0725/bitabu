# STAGE_05L — Linux test with real Claude Code chats: hooks path from an active venv

Closed 2026-12-03 · machine `desktop-4uf2dqm`.
This document is a snapshot and is not edited after closing. What is true today lives in `.worklog/`.

## What was done

Goal when it opened: Linux test with real Claude Code chats: hooks path from an active venv, a terminal session that can leave the board

The first run with real Claude Code chats, on the Linux machine where the work happens in parallel with Windows. The judge flow from the README matched to the commit id, the official git-to-graph built the graph, and the same log in git gave the same counts on both machines. Two real chats in the demo saw each other: the second one was stopped once with the reason and went through when the edit was repeated, and closing both emptied the board. Two fixes came out of it: hooks install now writes the full path when run from an active virtual environment (a chat started later does not have that environment), and `bitabu release` with no files takes a terminal session off the board. Checked on Windows: 81 tests pass, and hooks install writes the bare name from a global install and the full path from a virtual environment, active or not.

## Pitfalls

- `2026-12-03-jose-hooks-venv-active` — bitabu hooks install run with the virtual environment active wrote a bare `bitabu`: the shell found it only because of the activation, so a Claude Code chat started later found nothing and the hooks did nothing, quietly (Linux, real two-chat test). An active venv now counts as not on PATH, and the full path is written.

## Hand-overs

- `2026-12-03-jose-linux-real-chats`
  Done (Linux, Ubuntu, Python 3.14, Relate v1.5.0, git-to-graph 0.14.0, branch fix/hooks-venv-cli-session, commit ef7e3c7): README 'Try it in 2 minutes' and the three 'Why a graph' queries print exactly what the README shows (commits 4575df5, 7859db0); bitabu build used the official git-to-graph; on this repository log check and stage status match Windows (113 entries, 0 errors, last closed STAGE_05K). Two real Claude Code chats in bitabu-demo: the second chat's edit of src/receipts.py was stopped once with the reason and went through when repeated; closing both left the board empty. Fixed: hooks install from an active venv wrote a bare `bitabu` (hooks.self_command, in_active_venv); `bitabu release` with no files now ends a terminal session so it leaves the board, and a session that comes back starts anew (cli.coord_command, coord.claim); README and 2 tests; 81 tests pass. Next (Windows): check that hooks install still writes the bare name or the full path as before there, run the tests, confirm these entries, close STAGE_05L.

## Carried to the next stage

Nothing open. Still to do at the end: the video, the Devpost page and the submission tag.

## Files (5)

- `README.md`
- `src/bitabu/cli.py`
- `src/bitabu/coord.py`
- `src/bitabu/hooks.py`
- `tests/test_coord.py`

## Commits

- `ef7e3c7` Open stage 05L from a Linux test with real Claude Code chats: hooks install writes the full path from an active venv, bitabu release with no files leaves the board
- plus 4 uncommitted changes, to commit together with the closing entry
