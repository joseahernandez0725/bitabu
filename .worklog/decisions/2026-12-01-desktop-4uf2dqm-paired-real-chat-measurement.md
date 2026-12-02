---
type: decision
id: 2026-12-01-desktop-4uf2dqm-paired-real-chat-measurement
status: confirmed
stage: STAGE_05A
affects:
  - docs/measurements/2026-12-01-contentbu-empirical.md
  - README.md
  - src/bitabu/measure.py
supersedes: 2026-12-01-desktop-4uf2dqm-per-file-token-measure
---
Token savings are reported from the app's usage meter in paired real chats (same question, identical copies, one with BitaBu and one without), with answer quality checked; the per-file characters/4 figure of bitabu measure is shown only as an upper bound.
Why: The per-file estimate said about 42x; real chats showed -6% and -28% of whole context depending on the question. Only the paired measurement is a number the jury can trust.
