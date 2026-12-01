# STAGE_04A — Parallel work: sessions, claims, and a warning before editing a file …

Closed 2026-12-01 · machine `desktop-4uf2dqm`.
This document is a snapshot and is not edited after closing. What is true today lives in `.worklog/`.

## What was done

Goal when it opened: Parallel work: sessions, claims, and a warning before editing a file another chat holds

Chats working in the same repository now see each other. A board of sessions and the files each one holds lives in the
git common dir, so every worktree of the repository shares it. Claude Code hooks register a chat when it starts (and
tell it who else is working), make it hold each file it edits, stop another chat's edit of a held file once with the
reason, and release everything when the chat closes; agents can also `claim` a task by name over MCP. It was tested
with two real Claude Code chats on the play copy of the sample repo. The first round found that the warning, sent as an
"ask", was resolved silently because the chat ran in auto permission mode; the hook now stops the edit once and lets
the same edit through after the person agrees. Second round: chat 1 was stopped, showed the reason, asked the person,
and the repeated edit went through. Tests: 47 of 47, including two chats in separate worktrees and 20 hooks writing at
once.

## Decisions

- `2026-12-01-desktop-4uf2dqm-board-git-common-dir` — Sessions and claims live in <git-common-dir>/bitabu/sessions.json under a lock file: shared by every worktree of the repository on this machine, never committed, not in the Relate graph.
- `2026-12-01-desktop-4uf2dqm-editing-holds-file` — Editing a file makes the chat hold it ('editing'); a named claim replaces that, never the reverse; closing the chat or 30 minutes of silence releases everything.
- `2026-12-01-desktop-4uf2dqm-stop-once-then-allow` — A held file stops the other chat's edit once (deny, with the reason for the agent and a message for the person); the same edit made again within 10 minutes goes through. It never prevents editing.

## Pitfalls

- `2026-12-01-desktop-4uf2dqm-ask-invisible-auto-mode` — A PreToolUse hook that answers 'ask' is resolved without anyone seeing it when the chat runs in auto or bypassPermissions mode; to make sure a warning is read, deny once with a reason (the agent reads it) and add a systemMessage (the person sees it).
- `2026-12-01-desktop-4uf2dqm-no-setuptools-dev-launcher` — Python 3.14 ships without setuptools, so pip install -e . fails offline; until it is installed, hooks call python scripts/bitabu_dev.py, which runs BitaBu from the checkout.

## Changed during the stage

- `2026-12-01-desktop-4uf2dqm-stop-once-then-allow` supersedes `2026-12-01-desktop-4uf2dqm-warn-not-lock`

## Carried to the next stage

- STAGE_04B (optional): the hand-over draft when a chat closes (what it did, what it held, what is pending), proposed
  to the log for the person to confirm.
- STAGE_05 (delivery): `since_last_sync()` and its session-start summary, the dated token measurement, README with a
  tested install, video and Devpost.
- Not covered: two machines do not see each other's claims (they learn through git and the log); hooks exist only for
  Claude Code so far (other agents get the MCP tools).

## Files (8)

- `README.md`
- `scripts/bitabu_dev.py`
- `src/bitabu/cli.py`
- `src/bitabu/coord.py`
- `src/bitabu/hooks.py`
- `src/bitabu/mcp_server.py`
- `tests/test_build.py`
- `tests/test_coord.py`

## Commits

- `2be2c22` Stage 04A: parallel chats - sessions, claims, Claude Code hooks (warn before editing a held file)
- `2cad1fc` Propose stage 04A decisions and pitfall with bitabu log propose
- `8964c39` Pre-edit hook: stop once and tell the agent, then let the same edit through ('ask' is invisible in auto/bypass modes)
- `905ed5c` Propose stop-once-then-allow (supersedes warn-not-lock) and the 'ask' pitfall
- plus 6 uncommitted changes, to commit together with the closing entry
