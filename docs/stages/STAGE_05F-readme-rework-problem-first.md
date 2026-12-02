# STAGE_05F — README rework: problem first, try it, results, why a graph, the …

Closed 2026-12-01 · machine `desktop-4uf2dqm`.
This document is a snapshot and is not edited after closing. What is true today lives in `.worklog/`.

## What was done

Goal when it opened: README rework: problem first, try it, results, why a graph, the three pillars, commands, platforms, built during the hackathon, AI use, what we got wrong

The README now follows the finishing plan's order. It opens with the problem in one sentence and the three pillars in
three lines, then Try it in 2 minutes and Why a graph (both unchanged, the second still run by a test), Results (the
two dated measurements, −6% next to −35%, and the 42× per-file figure presented as a ceiling), the three pillars with
their main commands, a table of the 18 commands and another of the 11 MCP tools, Install, Platforms (Linux in CI,
macOS on the same path but not in CI, Windows through the included importer), Built during the hackathon (ContentBu
declared as a read-only sample), AI use, What we got wrong (the discarded measurement round, the coarse "reviewed"
rule, the hook warning nobody saw in auto mode, the flattering 42× estimate), the name and the license. The outdated
"Status: early" line is gone, changing numbers are rounded down, and Kiro appears only as an MCP-capable agent, not in
the pitch. Checked: no FYRB or ContaBu and no secrets anywhere in the files or the whole git history, every local link
exists, and 63 of 63 tests pass.

## Decisions

- `2026-12-01-desktop-4uf2dqm-readme-problem-first-honest` — The README leads with the problem and the three pillars, then Try it, Results, Why a graph; it reports only measured numbers (with −6% next to −35% and 42x as an upper bound), declares ContentBu as a read-only sample, states AI use, and lists what we got wrong; agents other than Claude Code are named only as MCP clients.

## Carried to the next stage

- Next: the minimal 3D graph view (`bitabu graph --html`, step 6A); its screenshot goes at the top of the README.
- Then: repository details (About, rename to `bitabu`, tag), video and Devpost, which the owner does or reviews.

## Files (1)

- `README.md`

## Commits

- `087693c` README rework: problem first, try it, results, why a graph, three pillars, commands, platforms, built during the hackathon, AI use, what we got wrong
- `9032dc9` Propose stage 05F decision with bitabu log propose
- plus 2 uncommitted changes, to commit together with the closing entry
