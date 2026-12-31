# STAGE_45 — The rest of CoordiBu's list: owners

Closed 2026-12-31 · machine `jose`.
This document is a snapshot and is not edited after closing. What is true today lives in `.worklog/`.

## What was done

Goal when it opened: The rest of CoordiBu's list: owners, messages between machines, clashes by line, and a measurement

Two machines on one repository can now say who owns what (`.bitabu-owners`: tasks, folders and stage numbers), leave each other messages through the repository's own remote (`bitabu send`, `bitabu inbox`), and see which lines are changed both here and in unfinished work elsewhere (`bitabu clashes`). An entry can be about a stage already closed (`--about`), and a stage can say which files it will touch (`--routes`). The warnings were measured on 17 public repositories: 799 stale tasks, and of 47 warnings read one by one, 12 were tasks whose text is no longer true, 23 still held and 12 were cosmetic. The labels are Claude's, not a person's. The measurement also showed that `bitabu build` stopped where a `tasks.md` had been deleted and written again; fixed. A page lists the stale tasks of one spec of a public repository from the browser. The pull request's CI passed on Linux, macOS and Windows with Relate 1.7.0, 217 tests.

The work of the pull request before this one (`afb6b3c`, `bc7096c`: stale answers without comments and spacing, `bitabu whatif`, `bitabu impact`, `bitabu stale --gate`, the stop before losing another chat's work) had no stage of its own; it is part of the same list.

## Carried to the next stage

Messages between two real machines, and the lost-work stop in real chats: neither has been tried. A person's reading of the labels in `docs/measurements/2026-12-31-warnings/labels.json`. The clearest noise left: warnings where only an import path changed (5 of the 47). After updating BitaBu, `bitabu hooks install` again in each repository that has its hooks.

## Files (24)

- `.github/workflows/pages.yml`
- `README.md`
- `docs/measurements/2026-12-31-warnings.md`
- `docs/measurements/2026-12-31-warnings/labels.json`
- `pages/try.html`
- `pages/try.js`
- `scripts/measure_warnings.py`
- `src/bitabu/brief.py`
- `src/bitabu/clashes.py`
- `src/bitabu/cli.py`
- `src/bitabu/coord.py`
- `src/bitabu/hooks.py`
- `src/bitabu/mail.py`
- `src/bitabu/mcp_server.py`
- `src/bitabu/owners.py`
- `src/bitabu/specs.py`
- `src/bitabu/stages.py`
- `src/bitabu/view_data.py`
- `src/bitabu/worklog.py`
- `src/bitabu/writer.py`
- `tests/test_build.py`
- `tests/test_machines.py`
- `tests/test_pages.py`
- `tests/test_revisits.py`

## Commits

- `58a13b5` Owners, stage ranges, messages between machines, clashes by line
- `78728ef` Measure the warnings on public repositories; a page to try one in the browser
- plus 1 uncommitted changes, to commit together with the closing entry
