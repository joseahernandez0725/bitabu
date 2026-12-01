---
type: pitfall
id: 2026-11-30-desktop-4uf2dqm-extensions-not-on-windows
status: confirmed
stage: STAGE_00
affects:
  - src/organized_work/build.py
supersedes: 
---
`relate extension install` fails on Windows: 'the extension channel serves macOS and Linux only'. Never call the official importer there.
Why it matters: build must pick the built-in importer on Windows.
