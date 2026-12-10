---
type: decision
id: 2026-12-09-desktop-4uf2dqm-repeatable-measurement
status: confirmed
stage: STAGE_21
affects:
  - scripts/measure_agents.py
  - scripts/measure_agents_expected.json
  - docs/measurements/2026-12-09-tomation.md
  - README.md
  - src/bitabu/queries.py
supersedes: 
---
The README's Results come from a measurement anyone can repeat: scripts/measure_agents.py asks each question 5 times with claude -p in two copies of facka/tomation at 563c2fe, with BitaBu and without, isolated with --strict-mcp-config and --setting-sources project,local, reads turns and tokens from Claude Code's JSON output and scores each answer against a hand-made list (scripts/measure_agents_expected.json). Reported as median and range; the 2026-12-01 measurement stays as history. bitabu stale now says that every listed task is stale when it shows several groups.
Why: One run per question on a private repository could not be repeated. Five runs with Opus: stale tasks in 5 turns instead of 10, 50% fewer input tokens, 22 s instead of 77, the same or better recall; before an edit, 36% fewer input tokens. In one run with BitaBu and two without, the agent listed only the first groups of stale tasks, so the answer now says the groups are only an order.
