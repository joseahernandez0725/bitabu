# STAGE_10 — BitaBu as a Claude Code plugin: one install, no pip, no hooks install, no claude mcp add

Closed 2026-12-09 · machine `jose`.
This document is a snapshot and is not edited after closing. What is true today lives in `.worklog/`.

## What was done

Goal when it opened: BitaBu as a Claude Code plugin: one install, no pip, no hooks install, no claude mcp add

BitaBu installs in Claude Code with one command and nothing else: the plugin brings the hooks, the MCP tools, the `bitabu` command for Claude's shell and four skills (`/bitabu:take`, `board`, `verify`, `stale`). It runs the checkout with the first Python 3.10+ it finds through `bin/bitabu`, a POSIX sh launcher, since BitaBu uses only the standard library: no pip, no virtual environment and no machine path in any settings file. `hooks/hooks.json` is `hooks.agent_hooks` written out, and a test keeps them equal. A plugin's hooks run in every project of the machine, so BitaBu acts only in repositories that use it (a `.worklog/` or a `.bitabu/`) and stays quiet where `bitabu hooks install` already put its hooks; it says so when relate is missing. The MCP server lives in `plugin.json`, because a root `.mcp.json` would also be this repository's own config. `claude plugin validate` passes, 100 tests pass, and a real Claude Code chat in a clean demo, with the plugin installed only there, got the start message, the 12 MCP tools, the brief from `/bitabu:take`, `bitabu claims` in its shell and a passing `/bitabu:verify`. Not tried on Windows, where the MCP server needs `sh` from Git Bash.

## Decisions

- `2026-12-09-jose-claude-plugin` — BitaBu ships as a Claude Code plugin from this repository (marketplace with source ./): bin/bitabu runs the checkout with the first Python 3.10+ it finds, since BitaBu uses only the standard library; hooks/hooks.json is hooks.agent_hooks written out; the MCP server is declared in plugin.json; skills /bitabu:take, board, verify and stale. Installed for every project, it acts only in repositories that use BitaBu (.worklog/ or .bitabu/), and stays quiet where bitabu hooks install already put its hooks.

## Pitfalls

- `2026-12-09-jose-plugin-mcp-json` — A .mcp.json at the root of this repository would be both the plugin's MCP config and this repository's own project config: opened here, Claude Code would offer a server whose ${CLAUDE_PLUGIN_ROOT} is empty. The plugin declares its server in .claude-plugin/plugin.json instead.

## Carried to the next stage

The next stages follow the improvement plan for the submission (closing 2026-12-11 18:00 PST): pitfalls in force stop the first edit of a file, the brief foresees files that change together, `since_last_sync` repeats a chat's start summary, then the README for the submission and the video. Still to try: the plugin on Windows.

## Files (13)

- `.claude-plugin/marketplace.json`
- `.claude-plugin/plugin.json`
- `README.md`
- `bin/bitabu`
- `hooks/hooks.json`
- `skills/board/SKILL.md`
- `skills/stale/SKILL.md`
- `skills/take/SKILL.md`
- `skills/verify/SKILL.md`
- `src/bitabu/cli.py`
- `src/bitabu/hooks.py`
- `src/bitabu/mcp_server.py`
- `tests/test_plugin.py`

## Commits

- `1f80ea0` Open stage 10: BitaBu as a Claude Code plugin, one install with no pip, hooks install or claude mcp add, acting only in repositories that use BitaBu, tried in a real Claude Code chat
- plus 3 uncommitted changes, to commit together with the closing entry
