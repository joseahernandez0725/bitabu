---
type: decision
id: 2026-12-09-jose-three-agents
status: confirmed
stage: STAGE_09
affects:
  - src/bitabu/hooks.py
  - src/bitabu/cli.py
supersedes: 
---
BitaBu speaks the hook protocols of Claude Code, Gemini CLI and Codex with one logic: bitabu hooks install --agent writes each agent's own settings (event names, edit tools, timeout units), and bitabu hook --agent reads what each sends and answers in its words (Gemini stops a tool with decision/reason; Codex names its files inside the apply_patch text).
Why: The three send the same fields (session_id, cwd, tool_input), so the board, the brief and the stop stay one implementation; only the edges differ. Chats of different agents in one repository then see and stop each other.
