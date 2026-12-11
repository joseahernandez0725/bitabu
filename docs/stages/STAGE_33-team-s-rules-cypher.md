# STAGE_33 — the team's rules in Cypher: queries in .bitabu-rules/ that should return nothing

Closed 2026-12-10 · machine `jose`.
This document is a snapshot and is not edited after closing. What is true today lives in `.worklog/`.

## What was done

Goal when it opened: the team's rules in Cypher: queries in .bitabu-rules/ that should return nothing, run read-only and shown in verify

A team's agreements, such as "every acceptance criterion has a task" or "a pitfall names its files", can now be written down as Cypher that should return nothing, one file per rule in `.bitabu-rules/` at the root (in git, beside `.bitabu-verify`), with `// rule:` and `// why:` lines. The new module `rules.py` loads and runs them on the graph opened read-only, each on its own, so a rule with an error is reported and the others still run, and one that tries to write fails and writes nothing (tested by counting the nodes). `bitabu rules` lists them (exit 0; `--strict` exits 1 when one is broken, for a team's CI); `verify` adds a `check` line for up to three broken rules, never a failure; the pull request comment of STAGE_31 lists them too. The hooks still do not open the graph. Two rules for BitaBu itself: a pitfall names the files it is about, and every acceptance criterion has a task; both hold here and in the demo. 162 tests pass.

## Decisions

- `2026-12-10-jose-team-rules-live-bitabu-rules` — Team rules live in .bitabu-rules/ as Cypher that should return nothing; they run read-only and warn in verify, never fail it.

## Carried to the next stage

Next: the files only one person knows (improvement 15).

## Commits

- none since the stage opened
- plus 10 uncommitted changes, to commit together with the closing entry
