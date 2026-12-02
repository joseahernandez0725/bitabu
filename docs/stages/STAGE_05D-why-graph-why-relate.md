# STAGE_05D — Why a graph (and why Relate): three real Cypher queries on the demo …

Closed 2026-12-01 · machine `desktop-4uf2dqm`.
This document is a snapshot and is not edited after closing. What is true today lives in `.worklog/`.

## What was done

Goal when it opened: Why a graph (and why Relate): three real Cypher queries on the demo in the README, and what Relate adds against what BitaBu adds

The README now has "Why a graph (and why Relate)", right after "Try it in 2 minutes": three questions, each with the
Cypher BitaBu runs and the output it prints on `bitabu demo`. "What changed under my feet?" returns task 2 and the
commit that did it, and the section shows that without the `REVISITED` condition the same query raises a false alarm
on task 4. "What do I need to know before touching this file?" walks file → task → requirements and the pitfall in
force. "Which docs went stale, and which commit did it?" returns the payments doc. The third question replaced "is
anyone else on this?" from the plan, because claims live in a file outside the graph and a Cypher query about them
would be false. A closing paragraph says what Relate provides (the embedded database, Cypher, its MCP server, the git
half of the graph through the official extension) and what BitaBu adds (specs, tasks, docs, `REVISITED`, the log),
why the graph is not in git and the log is, the directory store read with `--read-only=live`, and why the chat board is
the one piece outside the graph. A test reads the queries from the README, runs them on the demo and compares with the
output shown, including the false alarm; the queries were also pasted as-is into PowerShell and bash. Tests: 62 of 62.

## Decisions

- `2026-12-01-desktop-4uf2dqm-readme-queries-tested` — The README's 'Why a graph' queries are the real Cypher, shown with the output they print on bitabu demo, and a test runs them from the README and compares; the third question is 'which docs went stale' instead of 'is anyone else on this', because claims live outside the graph.

## Carried to the next stage

- Next: renamed paths in the log (step 4; entries stay immutable, `log check` stops warning about followed renames and
  `log list` shows the current path), then the README rework (step 5).

## Files (2)

- `README.md`
- `tests/test_readme_queries.py`

## Commits

- `0bf5c85` README: Why a graph (and why Relate), three real Cypher queries on the demo with their output
- `d0f886a` Propose stage 05D decision with bitabu log propose
- plus 2 uncommitted changes, to commit together with the closing entry
