# STAGE_34 — the files only one person knows: context_for, the brief and the pull request comment say who

Closed 2026-12-10 · machine `jose`.
This document is a snapshot and is not edited after closing. What is true today lives in `.worklog/`.

## What was done

Goal when it opened: the files only one person knows: context_for, the brief and the pull request comment say who, before a big change

If only one person changed a file lately and that person is away, nobody else knows it. `context_for` now says so after its "Who knows it" list ("Only Demo Author changed it in the last 180 days of the history: ask them before a big change, or do it together."), the brief adds a "known by one person" line for its routes, and the pull request comment of STAGE_31 asks for that person's review. The window ends at the newest commit in the graph, not today, so an old repository answers the same any day; renames are followed as in `CONTEXT_PEOPLE`; only names, never e-mails. It says nothing unless two people or more worked in the window, or every file of a one-person repository, such as BitaBu itself, would be flagged. In the demo, its payments file (only Demo Author) gets the line and its receipts file (Demo Author and Sam Rivera) does not; the README's example of the brief of `checkout/2` now shows it. 165 tests pass.

## Carried to the next stage

Next: Cypher in the browser (improvement 16).

## Commits

- none since the stage opened
- plus 7 uncommitted changes, to commit together with the closing entry
