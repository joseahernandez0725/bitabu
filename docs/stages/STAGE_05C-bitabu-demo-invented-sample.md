# STAGE_05C — `bitabu demo`: an invented sample repo that shows the three pillars

Closed 2026-12-01 · machine `desktop-4uf2dqm`.
This document is a snapshot and is not edited after closing. What is true today lives in `.worklog/`.

## What was done

Goal when it opened: bitabu demo: an invented sample repo that shows the three pillars in two minutes, without the private sample repo

A judge can now see the three pillars without the private sample repository. `bitabu demo` creates, in about three
seconds and with no network, an invented bakery repository (a requirements → design → tasks spec with five tasks, six
commits with fixed dates and author, a log with two decisions, a pitfall, a closed stage and an open one) and builds its
graph. Task 2 comes out stale (its code changed in a later commit and its spec lines did not), task 4 does not (its
change came with a revision of its own lines, `REVISITED`), the demo's payments doc comes out stale, `context_for` puts the
pitfall first, `claim` and `claims` show the board, and `stage close` drafts the open stage's document. Because dates
and author are fixed, the commit ids are the same on every machine, so the sample output in the README's new "Try it in
2 minutes" section matches what a judge will see; it was checked by comparison. Testing it like a judge, in an empty
folder, found three Windows-only problems (read-only git objects on `--force`, short and long forms of the user folder
in the printed `cd`, and a lock that raised `PermissionError` under contention and lost a claim), all fixed. The Linux
CI now builds the demo with Relate's official extension and requires its five tasks, the stale task 2 and a task 4 that
is not stale; it was green on Python 3.10 and 3.12. Tests: 59 of 59, three runs in a row.

## Decisions

- `2026-12-01-desktop-4uf2dqm-deterministic-demo` — bitabu demo builds an invented bakery repository with fixed dates and a fixed author, so the README's sample output and commit ids are the same on every machine; it refuses an existing folder, and --force deletes only a folder it created (marker file).

## Pitfalls

- `2026-12-01-desktop-4uf2dqm-windows-files-paths-locks` — On Windows, git's object files are read-only (rmtree needs a chmod retry), the working folder can be in short form (C:\Users\JOSALE~1) so paths must be compared resolved, and os.open(O_EXCL) on a lock being deleted raises PermissionError, not FileExistsError. All three showed up while testing bitabu demo.

## Carried to the next stage

- Next (STAGE_05D): "Why a graph (and why Relate)" in the README, with three real Cypher queries run on the demo and
  their output, and what Relate contributes against what BitaBu adds.
- Small: a stage document's title capitalizes the first word of the goal, which reads badly when the goal starts with a
  command name (fixed by hand here).

## Files (8)

- `.github/workflows/ci.yml`
- `README.md`
- `docs/measurements/2026-12-01-contentbu-empirical.md`
- `src/bitabu/cli.py`
- `src/bitabu/coord.py`
- `src/bitabu/demo.py`
- `src/bitabu/queries.py`
- `tests/test_demo.py`

## Commits

- `6b2de80` bitabu demo: an invented sample repo that shows the three pillars; Try it in 2 minutes
- `737a585` Propose stage 05C decision and pitfall with bitabu log propose
- plus 3 uncommitted changes, to commit together with the closing entry
