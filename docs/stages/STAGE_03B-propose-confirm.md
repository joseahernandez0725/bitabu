# STAGE_03B — Proposing and confirming log entries

Closed 2026-12-01 · machine `desktop-4uf2dqm` (Windows 10) · Relate v1.4.0.
This document is a snapshot and is not edited after closing. What is true today lives in `.worklog/`.

## What was done

The log can now be written without anyone editing an entry. An agent (or a person) proposes; the code fills in the
bookkeeping and checks it before anything is written; only a person confirms. A change of mind is a new entry that
supersedes the one in force.

## Commands and tools

| Command / MCP tool | Who | What |
|---|---|---|
| `propose_decision`, `propose_pitfall` (MCP) · `bitabu log propose` | Agent or person | Writes a new entry, born `proposed` |
| `bitabu log pending` | Person | What is waiting for approval |
| `bitabu log confirm <id or topic>` | Person only | `proposed` → `confirmed`, the only edit an entry ever gets |

The code fills in: id (`<date>-<machine>-<topic>`, a new suffix if the topic repeats), date, machine (host name, or
`BITABU_MACHINE`), the open stage, the folder, LF line endings. It refuses, writing nothing: a decision without a
reason, a path that does not exist (a renamed path is recorded as it is today), a closed stage, a `supersedes` that
does not exist or is no longer in force, a stage proposed by an agent. There is deliberately no confirm tool over MCP.

## Results

- This stage's three decisions were proposed with `bitabu log propose` on BitaBu's own repository and confirmed by the
  owner with `bitabu log confirm`; each confirmation changed exactly one line.
- The bad inputs tried were refused with a reason ("affects src/bitabu/nope.py, which does not exist in the
  repository"; "a decision needs its reason (why)").
- Tests: 30 of 30 (7 new on writing: proposing, refusals, renamed paths, supersede then confirm, repeated topics, an
  MCP agent that can propose but not confirm).
- Not done: a separate live agent session calling `propose_decision` (the in-process MCP test covers the protocol).

## Decisions (all confirmed)

- `2026-12-01-desktop-4uf2dqm-agents-propose-people-confirm`
- `2026-12-01-desktop-4uf2dqm-code-fills-checks`
- `2026-12-01-desktop-4uf2dqm-confirm-only-edit`

## Carried to the next stage

STAGE_03C: open and close stages from the tool, and draft the stage document from the log and git (this document was
still written by hand), refusing to close while entries of the stage are proposed.

## Commits

`03b0063` and the closing commit. Committed locally; the owner pushes.
