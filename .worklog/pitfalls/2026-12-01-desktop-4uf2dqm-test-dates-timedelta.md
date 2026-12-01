---
type: pitfall
id: 2026-12-01-desktop-4uf2dqm-test-dates-timedelta
status: confirmed
stage: STAGE_03D
affects:
  - tests/test_build.py
supersedes: 
---
Test commits get one day later each across the whole suite; build the date with timedelta, never as a day number, or the suite breaks past the 31st commit with a git error 128 that only shows when all tests run together.
