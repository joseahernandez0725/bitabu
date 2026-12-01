---
type: decision
id: 2026-11-30-desktop-4uf2dqm-agent-readable-answers
status: confirmed
stage: STAGE_02
affects:
  - src/organized_work/queries.py
supersedes:
---
Tool answers use repo-relative paths, name the commit behind every warning, list every requirement a task covers (text for the first four, keys for the rest) and cut long text at a word boundary.
Why: a real Claude Code session using `ow mcp` on the sample repo reported four stumbles: paths came back with the checkout prefix, "changed 1x" did not say which commit, requirements 4.4 to 4.6 were silently missing, and requirement text was cut mid-rule.
