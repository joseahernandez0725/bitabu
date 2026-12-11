# STAGE_39 — a real Claude Code chat with the 0.4.0 plugin picks a task with free_tasks and checks the log with …

Closed 2026-12-10 · machine `desktop-4uf2dqm`.
This document is a snapshot and is not edited after closing. What is true today lives in `.worklog/`.

## What was done

Goal when it opened: a real Claude Code chat with the 0.4.0 plugin picks a task with free_tasks and checks the log with search_log

One fresh Claude Code chat on Windows (`claude -p`, model `claude-opus-5-5`, Claude Code 2.1.345, no session kept, edits disallowed) ran in a new `bitabu demo` with the plugin 0.4.0 installed from the marketplace at local scope. The prompt asked it to pick the open task it would take next with `free_tasks`, and to look in the log with `search_log` for decisions or pitfalls before committing to it. What it did, in order, from the chat's own stream-json events:

1. At start the plugin's MCP server was connected and offered 14 tools (`mcp__plugin_bitabu_bitabu__*`); the chat loaded `free_tasks` and `search_log` with ToolSearch, since MCP tools are deferred.
2. `free_tasks` (with its session id): both open tasks free, checkout/3 (receipts) and checkout/5 (daily report).
3. `search_log` four times, two calls at a time: "daily report", "receipts hand-over Sam", "currency report receipts", "cents rounding tax totals". They returned the confirmed hand-over of receipts to Sam Rivera on sam-desktop, the pitfalls "never round before tax" and "format_cents(), never divide cents by 100 as floats", and the decision "amounts are stored in integer cents".
4. One `git show` to read the commit that gave receipts and the report one currency (`9aa295b`) and the hand-over commit.

It chose checkout/5, the daily report, and not checkout/3: `free_tasks` sees only the chats of this machine, while the log says receipts were handed over to a person on another machine, so taking it would likely duplicate their work. It listed what applies to the report from the log (one CURRENCY shared with receipts, integer cents, round once after tax, format_cents) and offered to claim checkout/5 once told to go ahead; it edited and claimed nothing. 8 turns, 19.9 s, 0.32 USD as Claude Code reports it, no permission denied.

What this shows: an agent does use the two tools as meant, and `search_log` caught what `free_tasks` cannot see — work promised to someone on another machine. The board is per machine (as the README's Limits say); the hand-over lives in the log.

## Carried to the next stage

A possible improvement, not done here: `free_tasks` could mention a confirmed hand-over that names the task (the graph has the Handover entry and the task key), so the board alone would say "handed over to Sam Rivera @ sam-desktop". For the submission: the README's counts if they changed, moving the submission tag to the last commit of main, and the Devpost texts (plugin version 0.4.0, 14 MCP tools, the number of tests).

## Commits

- none since the stage opened
- plus 1 uncommitted changes, to commit together with the closing entry
