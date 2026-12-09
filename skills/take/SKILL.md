---
name: take
description: Take a spec task with BitaBu (for example checkout/2) and get its brief - its routes, when it is done, its verification command and what to read first. Use when the person asks this chat to work on a task of the specs.
argument-hint: <spec>/<task number>
---

Take the task `$ARGUMENTS` for this chat. Call the MCP tool `claim` of the bitabu server with `task` set to the task
key and `session` set to the session id BitaBu gave this chat at the start; without the tool, run
`bitabu claim $ARGUMENTS --session <session id>` in the shell.

Show the brief as BitaBu returns it. If another chat already holds one of its files, say so and ask the person
before editing it. Keep to the brief's routes; editing anything else is stopped once by BitaBu, to ask the person.
