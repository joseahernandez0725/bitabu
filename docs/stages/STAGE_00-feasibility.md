# STAGE_00 — Feasibility

Closed 2026-11-30 · machine `desktop-4uf2dqm` (Windows 10) · Relate v1.4.0, telemetry off.
This document is a snapshot and is not edited after closing. What is true today lives in `.worklog/`.

## What was done

Before writing any product code, we checked that Relate can carry the idea on a Windows machine and that the central
question ("a task marked done whose code changed afterwards") has a usable answer on a real repository. The sample repo is
ContentBu, the author's earlier project, cloned read-only at commit `a1ed652` (98 commits, 12 specs in the
requirements → design → tasks shape). No code or file from it is part of this project.

## Results

| Check | Result |
|---|---|
| Relate installs and runs on Windows | Yes; queries in ~90 ms |
| Official `git-to-graph` / `fs-to-graph` on Windows | **No** — macOS and Linux only |
| `relate serve --mcp stdio` | Yes; initialize ~10 ms; `read_cypher`, `get_schema`, `write_cypher` |
| Readers while a writer is open, `.rl` file store | **No** — `storage locked` for everyone |
| Readers while a writer is open, directory store | Yes, with `--read-only` / `--read-only=live` |
| Relate's Markdown mode with git | **Conflicts** on `index.md`, `log.md`, `manifest.json` |
| Task → files from the commit that ticked the box | Links 381 of 393 done tasks |

The naive staleness rule flagged 92 % of done tasks. Requiring the file to be both in the completion commit and mentioned
in the task, and counting only later commits outside that spec's own work, left 44 warnings; the ones reviewed are real
(for example, a deployment task on `firebase.json` that later CI and theme work changed).

Reading what an agent would need today in the sample repo is large: about 10k tokens of steering, 320k of specs and 100k
of docs (characters ÷ 4, a reference only; the dated measurement comes later).

## Decisions

- `2026-11-30-desktop-4uf2dqm-directory-store` (proposed)
- `2026-11-30-desktop-4uf2dqm-own-log-format` (confirmed)

## Pitfalls

- `2026-11-30-desktop-4uf2dqm-extensions-not-on-windows`
- `2026-11-30-desktop-4uf2dqm-rl-file-locks`
- `2026-11-30-desktop-4uf2dqm-mcp-statement-param`
- `2026-11-30-desktop-4uf2dqm-crlf-line-endings`

## Carried to the next stage

- An importer for Windows (became `builtin-git-importer` in STAGE_01).
- The Python binding `relate-db` was not tried; no longer needed for now (see `mcp-stdio-client`).
- Deadline to confirm on Devpost (11 Dec according to a community post).
