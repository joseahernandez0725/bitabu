---
type: pitfall
id: 2026-12-01-desktop-4uf2dqm-official-extension-stdout
status: confirmed
stage: STAGE_05B
affects:
  - src/bitabu/build.py
  - .github/workflows/ci.yml
supersedes: 
---
Relate's official git-to-graph prints its import report on stdout; BitaBu must capture it (and pass it to stderr) so 'bitabu build' prints only JSON. Found in the first Linux CI run, where the JSON could not be parsed.
