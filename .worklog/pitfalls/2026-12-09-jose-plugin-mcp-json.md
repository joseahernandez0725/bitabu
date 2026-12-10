---
type: pitfall
id: 2026-12-09-jose-plugin-mcp-json
status: confirmed
stage: STAGE_10
affects:
  - .claude-plugin/plugin.json
supersedes: 
---
A .mcp.json at the root of this repository would be both the plugin's MCP config and this repository's own project config: opened here, Claude Code would offer a server whose ${CLAUDE_PLUGIN_ROOT} is empty. The plugin declares its server in .claude-plugin/plugin.json instead.
