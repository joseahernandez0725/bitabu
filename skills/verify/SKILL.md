---
name: verify
description: Check this chat's work with BitaBu before saying a task is done - the task's verification command, docs and task lines the change left behind, and log errors. Use before reporting a task as finished.
---

Call the MCP tool `verify` of the bitabu server with this chat's session id, or run
`bitabu verify --session <session id>` in the shell.

Show the result as BitaBu prints it. For every `check` line, say whether you acted on it and why; never call the
task done while a line says `FAILED`. BitaBu reports and does not decide: the person does.
