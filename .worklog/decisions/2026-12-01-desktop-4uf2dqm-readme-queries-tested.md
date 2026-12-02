---
type: decision
id: 2026-12-01-desktop-4uf2dqm-readme-queries-tested
status: confirmed
stage: STAGE_05D
affects:
  - README.md
  - tests/test_readme_queries.py
supersedes: 
---
The README's 'Why a graph' queries are the real Cypher, shown with the output they print on bitabu demo, and a test runs them from the README and compares; the third question is 'which docs went stale' instead of 'is anyone else on this', because claims live outside the graph.
Why: A judge must be able to copy and run them, and the README must never drift from what the code does; claims are a file, not graph nodes (many short-lived writers, one Relate writer), so a Cypher query about them would be false.
