# STAGE_05A — Delivery, part 1: since_last_sync and the session-start summary, a …

Closed 2026-12-01 · machine `desktop-4uf2dqm`.
This document is a snapshot and is not edited after closing. What is true today lives in `.worklog/`.

## What was done

Goal when it opened: Delivery, part 1: since_last_sync and the session-start summary, a dated token measurement, and a tested clean install

A chat now starts with a short `since_last_sync` summary (commits, new log entries, pending approvals, the open stage,
whether the graph is behind) from the session-start hook, `bitabu sync` or MCP; the hook never pulls or builds. A clean
install (fresh clone, fresh virtual environment) passed: the `bitabu` command, the tests and a build of BitaBu on its own
clone. The token question was settled by measuring, not estimating: the same question in two real Claude Code chats on
identical copies of the sample repo, one with BitaBu and one without, read from the app's usage meter. The first
round was discarded (a parent `.mcp.json` gave the control chat BitaBu too). Before editing a file the saving was small
(−6% of context, 8 turns instead of 12); for "which done tasks went stale" it was −28%, and that round showed BitaBu
missing tasks because any edit of a spec's tasks.md counted as reviewing every task in it. With the fix (a task is
reviewed only when a commit changes its own lines) the rerun found all of the other chat's tasks but one, with −35% of
context and 3 turns instead of 19. The per-file estimate of `bitabu measure` (about 42×) is kept only as an upper bound.
Closing this stage caught one more false positive in the document check: dated file names such as
`docs/measurements/2026-12-01-contentbu.md` were taken for log entry ids; ids inside paths no longer count. Tests: 53 of
53.

## Decisions

- `2026-12-01-desktop-4uf2dqm-paired-real-chat-measurement` — Token savings are reported from the app's usage meter in paired real chats (same question, identical copies, one with BitaBu and one without), with answer quality checked; the per-file characters/4 figure of bitabu measure is shown only as an upper bound.
- `2026-12-01-desktop-4uf2dqm-stale-reviewed-own-lines` — A done task is stale when a file it implements changed after it was ticked and no commit changed the task's own lines in tasks.md at that time or later ((:Commit)-[:REVISITED]->(:Task)); edits to other tasks in the same file do not count as a review.
- `2026-12-01-desktop-4uf2dqm-supersedes-line-not-stale` — A doc line that names both an entry and the entry that replaced it is a record of the change, not a stale citation.
- `2026-12-01-desktop-4uf2dqm-sync-light-hook` — since_last_sync reads only git and the log (no graph query), runs in the session-start hook, keeps its 'since' per machine in the git common dir, and only reports when the graph is behind: the hook never pulls or builds.

## Pitfalls

- `2026-12-01-desktop-4uf2dqm-mcp-json-reaches-subfolders` — An .mcp.json in a parent folder reaches chats opened in its subfolders: measurement copies (and demos meant to run without BitaBu) must live outside any folder that configures BitaBu.
- `2026-12-01-desktop-4uf2dqm-powershell-backtick-escapes` — PowerShell here-strings expand backtick escapes: a backtick before a letter (as in a Markdown code span like a commit sha starting with a) becomes a control character and the text silently changes. Write Markdown files with the file tools, not PowerShell strings.
- `2026-12-01-desktop-4uf2dqm-reviewed-means-own-lines` — A later commit that edits tasks.md for other tasks does not mean this task was reviewed; stale_tasks must count a task as reviewed only when that commit changed the task's own lines. Round 2 of the paired measurement missed 2.2, 1.1, 4.1, 4.3 and 3.3 because of this.

## Changed during the stage

- `2026-12-01-desktop-4uf2dqm-paired-real-chat-measurement` supersedes `2026-12-01-desktop-4uf2dqm-per-file-token-measure`
- `2026-12-01-desktop-4uf2dqm-stale-reviewed-own-lines` supersedes `2026-11-30-desktop-4uf2dqm-stale-filter`

## Carried to the next stage

The owner's finishing plan (no big new features; make Relate visible, make it run on the judges' machines, make it
understood in two minutes), one stage per step:

- CI on Linux through Relate's official `git-to-graph` extension, which has never run (first).
- `bitabu demo`: an invented sample repo showing the three pillars without the private sample repo.
- "Why a graph (and why Relate)" in the README, with real Cypher queries and their output on the demo.
- Renamed paths: entries stay immutable; `log check` stops warning about followed renames and `log list` shows the
  current path (decided with the owner).
- README rework, the 3D graph view (`bitabu graph --html`, minimal version first), repository details, video, Devpost.
- Not done: the Linux test, the text answer listing only three files per stale task.

## Files (15)

- `README.md`
- `docs/measurements/2026-12-01-contentbu-empirical.md`
- `docs/measurements/2026-12-01-contentbu.md`
- `src/bitabu/cli.py`
- `src/bitabu/hooks.py`
- `src/bitabu/mcp_server.py`
- `src/bitabu/measure.py`
- `src/bitabu/queries.py`
- `src/bitabu/specs.py`
- `src/bitabu/sync.py`
- `src/bitabu/worklog.py`
- `tests/test_build.py`
- `tests/test_revisits.py`
- `tests/test_sync.py`
- `tests/test_worklog.py`

## Commits

- `5446b81` Stage 05A: since_last_sync (CLI, MCP, session-start hook), bitabu measure, clean-install test
- `9a99ed0` Propose stage 05A decisions with bitabu log propose
- `2651b4a` Empirical token measurement with two real chats; README states the real (modest) saving
- `31d3634` Empirical measurement round 2: -28% context, 4 vs 19 turns; BitaBu's 'reviewed' rule found too coarse
- `976eb74` Document the paired real-chat measurement; record its findings in the log
- `577bec8` Stale tasks: reviewed means a commit changed the task's own lines; measurement round 2b
- plus 8 uncommitted changes, to commit together with the closing entry
