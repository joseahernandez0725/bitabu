# STAGE_16 — The plugin's version moves with every change, so claude plugin update brings the new code

Closed 2026-12-09 · machine `jose`.
This document is a snapshot and is not edited after closing. What is true today lives in `.worklog/`.

## What was done

Goal when it opened: The plugin's version moves with every change, so claude plugin update brings the new code

A test of the plugin on Windows, after the fix that starts its MCP server through git, found that claude plugin update compares versions only: with plugin.json still at 0.1.0, the machine kept the old plugin, whose server started with sh, until it was uninstalled and installed again. The version is now 0.2.0 in plugin.json, pyproject and bitabu.__version__, a test keeps the three equal, and the version moves with every change to the plugin; the README says how to update and that a copy from before 0.2.0 needs a reinstall. Reinstalled, the plugin worked in a real Claude Code chat on Windows: the start message, the MCP server connected with its 12 tools, claims, a task's brief, release, and since_last_sync with the session id. The README now says the plugin was tried on Linux and Windows.

## Decisions

- `2026-12-09-jose-plugin-version` — The plugin's version (plugin.json, the same as pyproject and bitabu.__version__, which a test keeps equal) moves with every change to the plugin's code or files, starting at 0.2.0.

## Carried to the next stage

Work continues on the Windows machine. Still to do for the submission: the repository's description on GitHub, the video and its link in the README, the Devpost page and the submission tag.

## Files (5)

- `.claude-plugin/plugin.json`
- `README.md`
- `pyproject.toml`
- `src/bitabu/__init__.py`
- `tests/test_plugin.py`

## Commits

- `591278c` Open stage 16: version 0.2.0, so claude plugin update brings the new plugin; the plugin tried on Windows
- plus 2 uncommitted changes, to commit together with the closing entry
