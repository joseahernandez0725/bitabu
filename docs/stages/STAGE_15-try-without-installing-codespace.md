# STAGE_15 — Try it without installing: a Codespace, the view published on GitHub Pages, and CI on Linux

Closed 2026-12-09 · machine `jose`.
This document is a snapshot and is not edited after closing. What is true today lives in `.worklog/`.

## What was done

Goal when it opened: Try it without installing: a Codespace, the view published on GitHub Pages, and CI on Linux, macOS and Windows

Improvement 6 of the plan for the submission: a judge can try BitaBu without installing anything. CI now runs on Linux (Python 3.10 and 3.12), macOS and Windows; Relate's PowerShell installer runs unattended on Windows, where all the tests run, the plugin launcher included. On every push CI builds the demo with Relate's official git-to-graph and with BitaBu's importer and compares nodes by label and relationships by type (the same 27 counts), and a test checks that bitabu stale in the demo prints exactly what Try it shows, on all three systems. A Codespace sets up Relate, its extension and BitaBu when it is created, and GitHub Pages publishes two views on every push to main: the demo and BitaBu's own repository with its real log. Trying them found two problems, both fixed: git-to-graph 0.14 needs glibc 2.39, so the first Codespace image (Debian 12) could not run it; the image is now Ubuntu 24.04 like CI, and bitabu build falls back to its own importer when the official one cannot run. And a test on Windows found that Claude Code starts a plugin's MCP servers outside Git Bash, where sh is not on the PATH; the plugin's server now starts through git, which runs it with its own sh, and CI on Windows checks it. bitabu sync gained --session for chats without MCP, and the manifest test reads git instead of the disk. 118 tests.

## Pitfalls

- `2026-12-09-jose-git-graph-glibc` — Relate's official git-to-graph 0.14 needs glibc 2.39, though Relate's installer accepts 2.35: on Debian 12 (glibc 2.36), the first Codespace image, it dies before speaking MCP ('the extension child ended its MCP session without an initialize request'). bitabu build in auto mode now falls back to BitaBu's importer, which writes the same schema, and says why; the Codespace uses Ubuntu 24.04 like the CI.
- `2026-12-09-jose-windows-plugin-mcp` — On Windows, Claude Code starts a plugin's MCP servers outside Git Bash (through cmd), where sh is not on the PATH ('sh' is not recognized), while hooks run in Git Bash and work. The plugin's MCP server now starts through git, which BitaBu needs anyway and which Git for Windows has on the PATH: git -c alias.bitabu-plugin=!sh runs the launcher with Git's own sh. Found testing the plugin on Windows; bitabu sync gained --session so a chat without MCP can still refresh its start summary.

## Carried to the next stage

To try on Windows: the plugin's MCP tools in a real chat after updating the plugin (CI already checks the launch). The view stays black without WebGL; a short notice would help. Still to do for the submission: the repository's description on GitHub, the video and its link in the README, the Devpost page and the submission tag.

## Files (14)

- `.claude-plugin/plugin.json`
- `.devcontainer/devcontainer.json`
- `.devcontainer/setup.sh`
- `.github/workflows/ci.yml`
- `.github/workflows/pages.yml`
- `README.md`
- `scripts/compare_importers.py`
- `src/bitabu/build.py`
- `src/bitabu/cli.py`
- `src/bitabu/hooks.py`
- `tests/test_build.py`
- `tests/test_plugin.py`
- `tests/test_readme_queries.py`
- `tests/test_sync.py`

## Commits

- `cbd9c78` Open stage 15: CI on Linux, macOS and Windows with both importers compared, a Codespace, and the view published on GitHub Pages
- `b7f6874` README: macOS and Windows in CI, both importers compared on every push
- `e6cb863` Codespace on Ubuntu 24.04, since git-to-graph 0.14 needs glibc 2.39; bitabu build falls back to its own importer when the official one cannot run
- `431bf96` The plugin's MCP server starts through git, since Windows starts MCP servers outside Git Bash; bitabu sync --session; the manifest test reads git, not the disk
- `53c61dd` README: Open in GitHub Codespaces, and the view published on GitHub Pages
- plus 3 uncommitted changes, to commit together with the closing entry
