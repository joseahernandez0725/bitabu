# STAGE_40 — stage names in the 3D view are cut to a readable length

Closed 2026-12-10 · machine `desktop-4uf2dqm`.
This document is a snapshot and is not edited after closing. What is true today lives in `.worklog/`.

## What was done

Goal when it opened: stage names in the 3D view are cut to a readable length, the full name stays in the hover box and the panel

In the 3D view of `bitabu graph` every stage was labelled with its whole name, "Stage 28 · " plus the goal it opened with, and BitaBu's own goals often run past 100 characters. With the team open, some fifty stages sit on one ring and their names turned into an unreadable band. In `graph_html.py` the 3D label of a stage is now cut to 34 characters with "…" (for example "Stage 21 · A measurement anyone c…"); the hover box, the panel and the search still use the full name, and the 2.5D and 2D views keep their short names as before. Tasks are not cut: a name like "checkout/2 · Card payments in src/payments.py" would lose its file. The demo's stage names are 31 characters or fewer, so the demo view, the screenshots and the GIF do not change. Checked in the browser on this repository's own graph (names readable in front, no console errors) and with the 170 tests, test_graph_html.py included.

## Carried to the next stage

Names at the back of the ring still cross a little, from the ring's shape; spreading stages over more than one ring would be the next step if that matters. For the submission: moving the submission tag to the last commit of main and the Devpost texts.

## Commits

- none since the stage opened
- plus 2 uncommitted changes, to commit together with the closing entry
