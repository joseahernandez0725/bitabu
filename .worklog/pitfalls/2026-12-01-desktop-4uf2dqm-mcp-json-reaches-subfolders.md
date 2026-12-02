---
type: pitfall
id: 2026-12-01-desktop-4uf2dqm-mcp-json-reaches-subfolders
status: confirmed
stage: STAGE_05A
affects:
  - docs/measurements/2026-12-01-contentbu-empirical.md
supersedes: 
---
An .mcp.json in a parent folder reaches chats opened in its subfolders: measurement copies (and demos meant to run without BitaBu) must live outside any folder that configures BitaBu.
