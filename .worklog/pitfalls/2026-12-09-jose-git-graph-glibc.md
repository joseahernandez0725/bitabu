---
type: pitfall
id: 2026-12-09-jose-git-graph-glibc
status: confirmed
stage: STAGE_15
affects:
  - src/bitabu/build.py
  - .devcontainer/devcontainer.json
supersedes: 
---
Relate's official git-to-graph 0.14 needs glibc 2.39, though Relate's installer accepts 2.35: on Debian 12 (glibc 2.36), the first Codespace image, it dies before speaking MCP ('the extension child ended its MCP session without an initialize request'). bitabu build in auto mode now falls back to BitaBu's importer, which writes the same schema, and says why; the Codespace uses Ubuntu 24.04 like the CI.
