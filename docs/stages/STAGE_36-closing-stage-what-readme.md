# STAGE_36 — closing stage: what the README says about Relate matches the code, the published demo opens whole

Closed 2026-12-10 · machine `jose`.
This document is a snapshot and is not edited after closing. What is true today lives in `.worklog/`.

## What was done

Goal when it opened: closing stage: what the README says about Relate matches the code, the published demo opens whole, and the text leads with coordination

The review of 10 December read the repository, the video and the Devpost entry; this stage brings in its fixes for the repository. What the README said about Relate did not match the code: no hook opens the graph (`hooks.py` uses only `coord` and `sync`), and what does open it (the MCP tools, the brief, `verify`, the commands, the view) uses `--read-only`, not `--read-only=live`. The three places that said otherwise now say so, a new section How it uses Relate (the contest template's title) gives the mode, why and what the graph models, with a table of where BitaBu uses each part of Relate, and a new decision replaces the one of 30 November that still spoke of hooks reading the graph. The published demo view opened with its tree folded and no red task; the front page of Pages and the README now link to `demo.html#all`. The text leads with what BitaBu is for: it coordinates AI chats, people and agents on one project, with a logbook checked against the code (README opening and its points, with In parallel first, `pyproject.toml`, the plugin and marketplace, the front page of Pages). Why a graph opens with the definition of coordination of Malone and Crowston (1994) and the four kinds of dependency BitaBu handles. A table For the judges points each criterion to its place. The counts say more than 190 log entries, more than 45 stage documents and more than 160 tests.

## Decisions

- `2026-12-10-jose-graph-relate-directory-store-bitabu` — The graph is a Relate directory store (.bitabu/graph), never a single .rl file: chats and MCP calls open it with --read-only while bitabu build or the live view writes it. The hooks never open the graph.

## Changed during the stage

- `2026-12-10-jose-graph-relate-directory-store-bitabu` supersedes `2026-11-30-desktop-4uf2dqm-directory-store`

## Carried to the next stage

Outside the repository: the same fixes in Devpost and YouTube, the gallery image that said "on the demo", the repository's description on GitHub, and the submission tag on the final commit.

## Commits

- none since the stage opened
- plus 8 uncommitted changes, to commit together with the closing entry
