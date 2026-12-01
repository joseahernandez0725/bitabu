# STAGE_01 — The derived graph

Closed 2026-11-30 · machine `desktop-4uf2dqm` (Windows 10) · Relate v1.4.0.
This document is a snapshot and is not edited after closing. What is true today lives in `.worklog/`.

## What was done

`ow build` derives one Relate graph from a repository: the git history in the same schema as Relate's `git-to-graph`,
and on top of it specs, requirements with their acceptance criteria, tasks, docs, the files each doc and task mentions,
the commit that ticked each task, and the files that implement it. The tool talks to Relate only through its MCP server,
so the same code runs on Linux and Windows.

## Files

| File | What |
|---|---|
| `src/organized_work/relate_client.py` | MCP stdio session: `read`, `write`, batched `write_rows` |
| `src/organized_work/gitimport.py` | Built-in importer, same Cypher and rules as git-to-graph v0.14 |
| `src/organized_work/specs.py` | Spec, requirement, task and doc indexer; mentions; task links |
| `src/organized_work/build.py` | `build`: official importer on macOS/Linux, built-in on Windows |
| `src/organized_work/cli.py` | `ow build`, `ow stats`, `ow query` |
| `tests/test_build.py` | 8 tests on an invented repo created by the test |

## Results

- Tests: 8 of 8 pass, including the central question on the invented repo.
- Sample repo: 95 commits (merges excluded), 1,002 files, 11 specs, 1,037 requirements and criteria, 550 tasks, 81 docs,
  890 mentions, 487 completion links. Build: 16 s (git 3 s, index 13 s). The sample clone was left untouched.
- The central question as one Cypher query over the graph: 39 stale tasks in 0.4 s (the STAGE_00 script found 44; to be
  explained in STAGE_02).

## Decisions

- `2026-11-30-desktop-4uf2dqm-builtin-git-importer` (confirmed)
- `2026-11-30-desktop-4uf2dqm-any-agent-any-machine` (confirmed)
- `2026-11-30-desktop-4uf2dqm-mcp-stdio-client` (proposed)
- `2026-11-30-desktop-4uf2dqm-english-names` (proposed)
- `2026-11-30-desktop-4uf2dqm-mit-license` (proposed)
- `2026-11-30-desktop-4uf2dqm-working-name-ow` (proposed)

## Pitfalls

- `2026-11-30-desktop-4uf2dqm-task-commits-are-coarse`

## Carried to the next stage

See `2026-11-30-desktop-4uf2dqm-stage-01-to-02`: `stale_docs()` and `context_for()` as named queries and MCP tools,
the 39 vs 44 difference, the proposed decisions, and the real name.

## Commit

Committed locally; not pushed. The owner publishes the repository.
