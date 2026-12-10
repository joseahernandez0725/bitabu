---
type: decision
id: 2026-12-09-jose-claude-plugin
status: confirmed
stage: STAGE_10
affects:
  - bin/bitabu
  - src/bitabu/hooks.py
  - src/bitabu/mcp_server.py
  - .claude-plugin/plugin.json
supersedes: 
---
BitaBu ships as a Claude Code plugin from this repository (marketplace with source ./): bin/bitabu runs the checkout with the first Python 3.10+ it finds, since BitaBu uses only the standard library; hooks/hooks.json is hooks.agent_hooks written out; the MCP server is declared in plugin.json; skills /bitabu:take, board, verify and stale. Installed for every project, it acts only in repositories that use BitaBu (.worklog/ or .bitabu/), and stays quiet where bitabu hooks install already put its hooks.
Why: One install instead of pip, hooks install and claude mcp add, and no machine path in any settings file. A plugin's hooks run in every project of the machine, so BitaBu must opt in per repository, by the log it already commits.
