# STAGE_22 — A GIF at the top of the README that tells in half a minute how BitaBu works

Closed 2026-12-09 · machine `desktop-4uf2dqm`.
This document is a snapshot and is not edited after closing. What is true today lives in `.worklog/`.

## What was done

Goal when it opened: A GIF at the top of the README that tells in half a minute how BitaBu works, made from the demo's real outputs and view by a script that regenerates it

The README now opens with a GIF of about half a minute that tells how BitaBu works on the demo: a ticked task whose code changed later, `bitabu demo` building the graph, `bitabu stale` naming the task and the commit, `context_for` before an edit with the file's pitfall and who knows it, and the view with two people and the stale task in red. `scripts/how_it_works_gif.py` makes it from the real output of those commands on the demo (sections left out are marked with an ellipsis) and from two screenshots of the demo's view, with Pillow and ffmpeg; they are tools for the README, not dependencies of BitaBu. Reviewing the frames caught two places where what the GIF showed was not what the command printed (a command line that did not match its output, and a line that goes to stderr), both fixed before publishing. The GIF weighs 0.2 MB. 132 tests.

## Decisions

- `2026-12-09-desktop-4uf2dqm-how-works-gif` — The README opens with a GIF of half a minute on the demo: a ticked task whose code changed later, bitabu demo, bitabu stale naming the task and the commit, context_for before an edit with the pitfall and who knows the file, and the view with two people and the stale task in red. scripts/how_it_works_gif.py makes it from the real outputs of those commands on the demo (sections left out are marked with an ellipsis) and from screenshots of the demo's view, with Pillow and ffmpeg, which are tools for the README and not BitaBu dependencies.

## Carried to the next stage

Next: the measurement anyone can repeat (stage 21), then main is frozen for the video and the submission.

## Files (3)

- `README.md`
- `docs/img/how-it-works.gif`
- `scripts/how_it_works_gif.py`

## Commits

- `3033f65` Open stage 22: a GIF at the top of the README on how BitaBu works, made from the demo's real outputs and view
- plus 2 uncommitted changes, to commit together with the closing entry
