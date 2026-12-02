# STAGE_05G — Minimal 3D graph view: bitabu graph --html, one offline file …

Closed 2026-12-01 · machine `desktop-4uf2dqm`.
This document is a snapshot and is not edited after closing. What is true today lives in `.worklog/`.

## What was done

Goal when it opened: Minimal 3D graph view: bitabu graph --html, one offline file, read-only, with the data it needs added to BitaBu first

The project can now be seen. `bitabu graph --html` writes one read-only HTML file that opens with a double click and
no network: project, teams, stages, tasks and each stage's commits from top to bottom, the stale task in red, a task in
two stages with two lilac lines, and panels for the log, a task (why it is stale, its decisions, pitfalls, stale docs,
files and holder) and a stage's commits (each one's effect). The data was added to BitaBu first (`view_data.py`: teams,
stage owners, tasks and commits per stage, last activity) so the view invents nothing; three.js, three-spritetext and
3d-force-graph (MIT) are bundled with their licenses. Rendering and using it found real problems, all fixed: the stale
task was hidden under the closed stage although an open stage's commit made it stale; the depth shading dimmed the
whole picture; the tasks piled up; the owner found that the right button zoomed and the wheel button did nothing
(TrackballControls; now OrbitControls), that green teams looked like open tasks (now amber), that the Commits node
should hang straight below its stage, and that 2D did nothing (now it flattens, faces front and stops rotation). It was
checked in the built-in browser through a local server, and the README screenshot was exported from the WebGL canvas.
Tests: 69 of 69.

## Decisions

- `2026-12-01-desktop-4uf2dqm-offline-bundled-view` — bitabu graph --html writes one read-only HTML file that inlines three.js 0.150.1, three-spritetext 1.8.2 and 3d-force-graph 1.73.4 (MIT, kept in src/bitabu/vendor with their licenses) and the data from view_data; no CDN, no network; graph.html#all opens everything with every name for screenshots and recordings.
- `2026-12-01-desktop-4uf2dqm-view-colors-layout-2d` — In the graph view teams are amber (#F4B400 when active, a darker amber when idle) so they do not look like open tasks (green); each stage's Commits node sits straight below its stage, half a level under the tasks; 2D flattens the nodes onto one plane, looks from the front and turns rotation off.
- `2026-12-01-desktop-4uf2dqm-view-last-activity` — A team's last activity is the latest of its chats' last hook on this machine's session board and its commits, kept in UTC and shown in local time; a team is active if it acted in the last 5 minutes. Early stages recorded with a single closed entry use it as their opening too.
- `2026-12-01-desktop-4uf2dqm-view-stage-tasks-stale` — A stage's tasks are those whose own lines a commit of the stage changed (REVISITED) and those a commit of the stage left stale; so the stale task of an open stage is visible when the view opens, with a second, lilac line to the stage it came from.
- `2026-12-01-desktop-4uf2dqm-view-teams-owners` — In the graph view a team is git author + machine; a stage's owner is the team that opened it (machine from the stage entry's id, which is split at 'stage-<nn>' because an id alone is ambiguous; author from the commit that added the entry). Other teams of a stage are the other authors of its commits, with an unknown machine, since git does not record machines.

## Pitfalls

- `2026-12-01-desktop-4uf2dqm-trackball-mouse-buttons` — In 3d-force-graph's default TrackballControls, mouseButtons values are compared with event.button (LEFT/MIDDLE/RIGHT pick rotate/zoom/pan by button number), so setting MIDDLE and RIGHT to 2 made the right button zoom and the wheel button do nothing. Use controlType 'orbit', where mouseButtons map buttons to THREE.MOUSE actions; and test the wheel with a real scroll, since a synthetic WheelEvent does not zoom.

## Changed during the stage

- `2026-12-01-desktop-4uf2dqm-view-stage-tasks-stale` supersedes `2026-12-01-desktop-4uf2dqm-view-stage-tasks-commits`

## Carried to the next stage

- The rest of the code (owner's order: code before the video): the extras of step 6B (`--serve` with refresh, the
  pulse on claimed tasks, last activity, search), the stale answer listing at most three files, stage titles that
  capitalize a command name, macOS in CI.
- Then repository details (About, rename to `bitabu`, tag), video and Devpost.

## Files (14)

- `.github/workflows/ci.yml`
- `README.md`
- `docs/img/graph.png`
- `pyproject.toml`
- `src/bitabu/cli.py`
- `src/bitabu/graph_html.py`
- `src/bitabu/vendor/3d-force-graph.min.js`
- `src/bitabu/vendor/LICENSE-3d-force-graph.txt`
- `src/bitabu/vendor/LICENSE-three-spritetext.txt`
- `src/bitabu/vendor/LICENSE-three.txt`
- `src/bitabu/vendor/three-spritetext.min.js`
- `src/bitabu/vendor/three.min.js`
- `src/bitabu/view_data.py`
- `tests/test_graph_html.py`

## Commits

- `98a284a` View data for bitabu graph: teams, stage owners, tasks and commits per stage, task states, the log
- `381ecbe` Propose stage 05G view-data decisions with bitabu log propose
- `045e0fb` bitabu graph --html: the project as a 3D view in one offline, read-only HTML file
- `79df0c8` Propose stage 05G view decisions with bitabu log propose
- `c50f9ea` Graph view: tasks spread apart, screenshot in the README (docs/img/graph.png)
- `6e4161d` Graph view: OrbitControls, so the wheel button and the right button move the view
- `fb4ac50` Propose the mouse-buttons pitfall with bitabu log propose
- `3819807` Graph view: teams are green (bright when active, dark when idle); screenshot updated
- `0a89ef2` Graph view: amber teams, each stage's Commits straight below it half a level under the tasks, a working 2D mode
- plus 7 uncommitted changes, to commit together with the closing entry
