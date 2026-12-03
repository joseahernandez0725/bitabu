---
type: handover
id: 2026-12-03-jose-linux-real-chats
status: confirmed
stage: STAGE_05L
affects:
  - src/bitabu/hooks.py
  - src/bitabu/cli.py
  - src/bitabu/coord.py
  - tests/test_coord.py
  - README.md
supersedes: 
---
Done (Linux, Ubuntu, Python 3.14, Relate v1.5.0, git-to-graph 0.14.0, branch fix/hooks-venv-cli-session, commit ef7e3c7): README 'Try it in 2 minutes' and the three 'Why a graph' queries print exactly what the README shows (commits 4575df5, 7859db0); bitabu build used the official git-to-graph; on this repository log check and stage status match Windows (113 entries, 0 errors, last closed STAGE_05K). Two real Claude Code chats in bitabu-demo: the second chat's edit of src/receipts.py was stopped once with the reason and went through when repeated; closing both left the board empty. Fixed: hooks install from an active venv wrote a bare `bitabu` (hooks.self_command, in_active_venv); `bitabu release` with no files now ends a terminal session so it leaves the board, and a session that comes back starts anew (cli.coord_command, coord.claim); README and 2 tests; 81 tests pass. Next (Windows): check that hooks install still writes the bare name or the full path as before there, run the tests, confirm these entries, close STAGE_05L.
