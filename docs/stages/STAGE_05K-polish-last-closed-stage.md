# STAGE_05K — Polish: last closed stage by date, an agent connected over MCP and hooks from a clean install

Closed 2026-12-02 · machine `desktop-4uf2dqm`.
This document is a snapshot and is not edited after closing. What is true today lives in `.worklog/`.

## What was done

Goal when it opened: Polish: last closed stage by date, an agent connected over MCP and hooks from a clean install

An agent was connected the way a judge would do it, from the clean install of 05J: `bitabu hooks install` in the demo, two chats simulated through the four hooks with the JSON Claude Code sends, and an MCP client talking to `bitabu mcp` over stdio. The MCP server worked at once (handshake, the 11 tools, claims, a clear error for a decision with no reason), but the hooks did nothing at all: on Windows they read the agent's JSON from a pipe decoded in the ANSI code page, so a folder with an accent (the demo sat under a user folder with an "é") named no repository, and a hook that fails ends quietly by design. They now read the bytes as UTF-8, and a test with an accented folder fails on the old code and passes on the new one. With that, the whole flow works: the first chat gets its summary, the second sees the first, its edit of a held file is stopped once with the reason and goes through the second time, and closing both releases everything. Two more fixes from the same run: `hooks install` wrote a bare `bitabu`, which names nothing when BitaBu lives in a virtual environment that is not active when the agent starts, so it now writes the program's full path in that case (and keeps `bitabu` for a committed settings file), replaces its own earlier entries whatever path they used, and prints the matching `claude mcp add` line; and `bitabu stage status` named the last closed stage by the highest name (STAGE_07) instead of the one closed last (STAGE_05J).

## Carried to the next stage

The flow a judge follows has now been run end to end from a clean install: install, demo, README commands, the Cypher queries, the view, the hooks and MCP. Still not tried: a real Claude Code chat on a second machine (this stage simulated the hooks with Claude Code's JSON). The `submission-relate` tag goes on the last commit, when the entry is sent; then the video and the Devpost page.

## Files (6)

- `README.md`
- `src/bitabu/cli.py`
- `src/bitabu/hooks.py`
- `src/bitabu/stages.py`
- `tests/test_coord.py`
- `tests/test_stages.py`

## Commits

- `d1cef2b` Hooks read the agent's UTF-8 on Windows (a path with an accent made them do nothing), hooks install writes the full path when bitabu is not on PATH and prints the MCP line, stage status names the stage closed last
- plus 2 uncommitted changes, to commit together with the closing entry
