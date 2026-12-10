---
type: decision
id: 2026-12-09-jose-plugin-version
status: confirmed
stage: STAGE_16
affects:
  - .claude-plugin/plugin.json
  - pyproject.toml
  - src/bitabu/__init__.py
supersedes: 
---
The plugin's version (plugin.json, the same as pyproject and bitabu.__version__, which a test keeps equal) moves with every change to the plugin's code or files, starting at 0.2.0.
Why: claude plugin update compares versions only: with plugin.json still at 0.1.0, a Windows machine kept the old plugin, whose MCP server started with sh, after updating the marketplace, until it was uninstalled and installed again.
