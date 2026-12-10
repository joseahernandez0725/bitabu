---
type: pitfall
id: 2026-12-09-jose-windows-plugin-mcp
status: confirmed
stage: STAGE_15
affects:
  - .claude-plugin/plugin.json
  - src/bitabu/cli.py
supersedes: 
---
On Windows, Claude Code starts a plugin's MCP servers outside Git Bash (through cmd), where sh is not on the PATH ('sh' is not recognized), while hooks run in Git Bash and work. The plugin's MCP server now starts through git, which BitaBu needs anyway and which Git for Windows has on the PATH: git -c alias.bitabu-plugin=!sh runs the launcher with Git's own sh. Found testing the plugin on Windows; bitabu sync gained --session so a chat without MCP can still refresh its start summary.
