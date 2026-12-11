# STAGE_35 — Cypher in the browser: the README's four queries on the saved demo store

Closed 2026-12-10 · machine `jose`.
This document is a snapshot and is not edited after closing. What is true today lives in `.worklog/`.

## What was done

Goal when it opened: Cypher in the browser: the README's four queries on the saved demo store, in Relate's WebAssembly build on Pages

Judges can now run the README's Cypher with nothing to install. Pages publishes a third page, `cypher.html`: the saved demo store, exported to JSON by `scripts/export_graph_json.py` (65 nodes, 297 relationships, `Commit.authored_at` sent as text and turned back with `datetime()` so the date comparisons hold), loaded into Relate's WebAssembly build. `scripts/fetch_relate_wasm.sh` fetches `@relate/relate-wasm` 1.6.0 from npm and checks it against the sha512 npm publishes before copying `relate.js`, `relate_bg.wasm`, its snippet and its `package.json` (the package has no LICENSE file; its license, Apache-2.0, is in that file). The page has one button per query of `pages/queries.json`, which a test keeps equal to the README's Why a graph, a box to write another, the table and the time; everything comes from the same site. Tried in a headless Chromium: the four queries return exactly the rows the README shows. The two views keep their check against scripts from elsewhere, now limited to them. 168 tests pass.

## Decisions

- `2026-12-10-jose-cypher-page-loads-saved-demo` — The Cypher page loads the saved demo store, exported as JSON, into relate-wasm pinned with its npm integrity; the offline view stays without network.

## Carried to the next stage

Next: the closing stage, with the fixes and texts of the review of 10 December.

## Commits

- none since the stage opened
- plus 9 uncommitted changes, to commit together with the closing entry
