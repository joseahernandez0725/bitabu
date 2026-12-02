# STAGE_05H — Graph view extras: bitabu graph --serve refreshing every 5 s, a …

Closed 2026-12-02 · machine `desktop-4uf2dqm`.
This document is a snapshot and is not edited after closing. What is true today lives in `.worklog/`.

## What was done

Goal when it opened: Graph view extras: bitabu graph --serve refreshing every 5 s, a pulse on claimed tasks, last activity time, search

The view now follows the work while it happens. `bitabu graph --serve` serves the page and its data on 127.0.0.1 and the page asks for fresh data every 5 s, so a claim made in another chat shows up as a pulsing ring on its task within seconds, and a new commit rebuilds the graph once. Teams show when they last acted, and a search box flies the camera to a task or a stage. While reviewing the view two problems showed up and were fixed in the same stage: the grey Commits node looked like a done task (it is blue now), and the 2D view was a flattened 3D view where long names overlapped; 2D is now a flat tree with one row per level and short names, chosen after comparing it with three radial top views (project in the centre) on the demo and on this repository's 15 stages. The camera framing also moved off `zoomToFit`, which could leave the camera inside a node while the layout was starting.

## Decisions

- `2026-12-02-desktop-4uf2dqm-pulse-activity-search` — A claimed task gets a ring that pulses while the holding chat acted in the last 5 minutes and stays still (dimmer) when it is idle; the pulse adds to the task's color, never replaces it. Teams show their last activity as 'x min ago (time)' in local time, and search opens a task's or stage's branches and flies the camera to it.
- `2026-12-02-desktop-4uf2dqm-tree-2d-view` — The 2D button shows a flat tree, one row per level with every task in its own column, so links do not cross; a task's link to an earlier stage is a faint curve that lights up under the pointer, and names are short in 2D and full in the tooltip and the panel. Commits nodes are blue, so grey means only a done task.
- `2026-12-02-desktop-4uf2dqm-serve-live-view` — bitabu graph --serve answers the page and data.json on 127.0.0.1 only; it reads the session board on every request and rebuilds the graph only when HEAD changes (one rebuild at a time, readers wait); the page polls data.json every 5 s, keeps node positions, and shows what changed in a short notice. Read-only: it serves GET and nothing else.

## Pitfalls

- `2026-12-02-desktop-4uf2dqm-zoomtofit-lags` — 3d-force-graph's `zoomToFit` measures the drawn objects, which can lag behind the node positions while the layout starts; the view frames the camera from the nodes' own positions instead.

## Carried to the next stage

The code items of the finishing plan are done. Small leftovers: the stale answer lists at most 3 files per task, and a stage title can capitalize a command name. Next: the About text and topics, renaming the repository to `bitabu`, then the video and the Devpost page.

## Files (5)

- `README.md`
- `src/bitabu/cli.py`
- `src/bitabu/graph_html.py`
- `src/bitabu/view_data.py`
- `tests/test_graph_html.py`

## Commits

- `3d9f471` Graph view extras: bitabu graph --serve (5 s refresh), pulse on claimed tasks, last activity time, search
- `b3ccd94` Propose stage 05H decisions with bitabu log propose
- plus 3 uncommitted changes, to commit together with the closing entry
