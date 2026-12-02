# STAGE_05B — CI on Linux through Relate's official git-to-graph extension, so …

Closed 2026-12-01 · machine `desktop-4uf2dqm`.
This document is a snapshot and is not edited after closing. What is true today lives in `.worklog/`.

## What was done

Goal when it opened: CI on Linux through Relate's official git-to-graph extension, so BitaBu is proven where the judges will run it

BitaBu now runs in GitHub Actions on Linux (Python 3.10 and 3.12) the way a judge on Linux or macOS would run it:
Relate installed with its official script (signature verified), Relate's official `git-to-graph` extension installed,
all tests, then `bitabu build` on BitaBu's own repository, which must use the official extension and must leave
`Commit`, `File`, `Person`, `Entry` and `Stage` nodes, followed by `stale`, `context`, `log check` and `stage status`.
That path had never run before. The first run found one real defect: the extension prints its import report on stdout,
so `bitabu build` did not print clean JSON; the report now goes to stderr and its first line is kept as
`official_report`. The second run was green: "imported 35 commits, 1 people, 125 files (221 TOUCHED, 857 CO_CHANGED
edges)". The schema the official extension leaves matches what BitaBu expects (paths prefixed with the checkout folder,
`Commit.sha`, `subject` and `files_changed`, `Person.email` with `AUTHORED`, `CO_CHANGED` from the smaller path to the
larger with `count`), so no schema decision was needed. CI and license badges are at the top of the README.

## Pitfalls

- `2026-12-01-desktop-4uf2dqm-official-extension-stdout` — Relate's official git-to-graph prints its import report on stdout; BitaBu must capture it (and pass it to stderr) so 'bitabu build' prints only JSON. Found in the first Linux CI run, where the JSON could not be parsed.

## Carried to the next stage

- Next: `bitabu demo` (STAGE_05C). The CI cannot require `Task` nodes yet because BitaBu's own repository has no specs;
  once the demo exists, the CI builds it and requires its tasks, including the stale one.
- Optional: macOS in the CI matrix (Relate's installer supports it; left out to save CI minutes).

## Files (3)

- `.github/workflows/ci.yml`
- `README.md`
- `src/bitabu/build.py`

## Commits

- `1267c76` CI on Linux: Python 3.10 and 3.12, Relate's official git-to-graph extension, BitaBu on its own repo
- `8515678` build: the official extension's report goes to stderr; stdout is only JSON
- plus 2 uncommitted changes, to commit together with the closing entry
