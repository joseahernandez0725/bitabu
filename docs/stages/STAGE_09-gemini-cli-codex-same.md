# STAGE_09 — Gemini CLI and Codex: the same hooks in their own settings and words

Closed 2026-12-09 · machine `jose`.
This document is a snapshot and is not edited after closing. What is true today lives in `.worklog/`.

## What was done

Goal when it opened: Gemini CLI and Codex: the same hooks in their own settings and words, so chats of three agents share one board

The board, the brief and the stop now reach Gemini CLI and Codex, not only Claude Code. The three send the same fields (session_id, cwd, tool_input), so one logic serves all: `bitabu hooks install --agent gemini|codex` writes each agent's own settings (event names, edit tools, timeout units), and `bitabu hook --agent` answers in each one's words: Gemini stops a tool with decision/reason, and Codex names the files it edits inside its apply_patch text, so one patch over several files is checked file by file. Tried on Linux in the demo with Claude Code, Gemini CLI 0.73.0 and Codex 0.175.0: a Claude Code chat took checkout/3; Gemini's start message showed it, and its edit of src/receipts.py was blocked with the reason; Codex's start message showed it too, its edit was blocked by the hook, it asked the person, and the edit went through once the person agreed; every agent left the board when it closed. Google no longer lets a personal account sign in to Gemini CLI, so the test used an API key, which the person created and typed into Gemini CLI itself. 92 tests pass.

## Decisions

- `2026-12-09-jose-three-agents` — BitaBu speaks the hook protocols of Claude Code, Gemini CLI and Codex with one logic: bitabu hooks install --agent writes each agent's own settings (event names, edit tools, timeout units), and bitabu hook --agent reads what each sends and answers in its words (Gemini stops a tool with decision/reason; Codex names its files inside the apply_patch text).

## Pitfalls

- `2026-12-09-jose-codex-exec-mcp` — Codex runs without a person (codex exec) cancel every MCP call that needs an approval; BitaBu's start message tells a chat to call context_for before editing, so such a chat stops before editing and the edit hook never runs. Approve BitaBu's tools in Codex's settings for unattended runs; in the Codex app the person approves them and it works.
- `2026-12-09-jose-codex-session-end` — Codex keeps its chats in a background server (codex app-server): SessionEnd runs about a minute after you leave, with /quit or by closing the window, and it clamps a SessionEnd hook timeout to 3 s. A Codex chat also opens its session, and runs SessionStart, only with its first message.

## Carried to the next stage

STAGE_10 starts with BitaBu as a Claude Code plugin: one install, no pip, no hooks install, no `claude mcp add`. Google is moving Gemini users to Antigravity, which could get the same hooks later. Still to do at the end: the video, the Devpost page and the submission tag.

## Files (4)

- `README.md`
- `src/bitabu/cli.py`
- `src/bitabu/hooks.py`
- `tests/test_coord.py`

## Commits

- `dbc41a7` Open stage 09: the same hooks for Gemini CLI and Codex, so chats of three agents share one board, tried with Claude Code, Gemini CLI and Codex in the demo
- plus 4 uncommitted changes, to commit together with the closing entry
