# STAGE_02 — Stale detection and context

Closed 2026-11-30 · machine `desktop-4uf2dqm` (Windows 10) · Relate v1.4.0.
This document is a snapshot and is not edited after closing. What is true today lives in `.worklog/`.

## What was done

The heart of the product. BitaBu now answers, with the commit as evidence, which done tasks and which docs stopped
matching the code, and gives an agent what it needs before touching a file. The same answers are served over MCP, and a
real Claude Code session used them on the sample repo. The project also got its name (BitaBu, command `bitabu`, alias
`bi`), the Apache-2.0 license, and sub-stage numbering.

## Tools

| Command / MCP tool | Answers |
|---|---|
| `bitabu stale` / `stale_tasks` | Done tasks whose code changed after they were ticked, grouped by the commit that caused it |
| `bitabu stale --docs` / `stale_docs` | Docs that mention code changed after the doc was last edited |
| `bitabu context <file>` / `context_for` | Tasks and requirements behind a file, docs that cite it, recent commits, coupled files |
| `bitabu mcp` | The three tools over MCP stdio, for any agent |

## Results on the sample repo (ContentBu, read-only clone at `a1ed652`)

- 66 stale done tasks under the strict rule; the top cause, commit `1b83042` ("hosted demo"), left 13 tasks unreviewed.
- A reviewed example: task `business-data/2.1` (code layer) was done, then `6a404b4` changed how the layer works;
  requirement 4.5 deserves a look.
- 27 docs mention code changed after them, led by the specs' `design.md` files.
- `context_for` answers in about 0.3 s with about 560 tokens, against roughly 430k tokens of specs and docs in the repo
  (characters ÷ 4; the dated measurement is still to come).
- 39 (graph) vs 44 (STAGE_00 script) explained: the script matched bare file names anywhere, the graph ignored them;
  bare names now resolve inside the task's completion commit.
- A real Claude Code session loaded `bitabu mcp`, called all three tools without errors and reached the right
  conclusions. Its four stumbles were fixed (`agent-readable-answers`).
- Tests: 13 of 13, including an MCP session run as a process.

## Decisions (all confirmed)

- `2026-11-30-desktop-4uf2dqm-stale-filter`
- `2026-11-30-desktop-4uf2dqm-bare-names-in-commit`
- `2026-11-30-desktop-4uf2dqm-own-mcp-server`
- `2026-11-30-desktop-4uf2dqm-group-by-cause`
- `2026-11-30-desktop-4uf2dqm-agent-readable-answers`
- `2026-11-30-desktop-4uf2dqm-sub-stages`
- `2026-11-30-desktop-4uf2dqm-apache-license` (supersedes `mit-license`)
- `2026-11-30-desktop-4uf2dqm-name-bitabu` (supersedes `working-name-ow`)

The decisions of STAGE_00 and STAGE_01 that were still proposed were confirmed by the owner in this stage.

## Pitfalls

- `2026-11-30-desktop-4uf2dqm-same-spec-commits`
- `2026-11-30-desktop-4uf2dqm-renames-break-affects`

## Carried to the next stage

- The log verifier must follow git renames: the rename to `src/bitabu/` left 16 `affects` paths pointing at
  `src/organized_work/` (STAGE_03A).
- Hooks (session start, before edit, commit) are not built yet.
- Not yet tried with a second agent (Codex or Gemini CLI) or on the Linux machine.

## Commits

`6261409`, `725a7fa`, `531ea40`, `6a0f6f2`, and the closing commit. Committed locally; the owner pushes.
