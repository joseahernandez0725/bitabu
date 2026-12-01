# Empirical measurement — contentbu at 1ed652, 2026-12-01

Same question, two fresh Claude Code chats, two identical copies of the repository outside any BitaBu config
(D:\Proyectos\medicion\contentbu-control and …\contentbu-bitabu). Model claude-opus-5-5, same settings.
Numbers from the app's usage meter at the end of each chat (final context window).

Question: "Voy a modificar `apps/contentbu/private-capture/src/transactions/codeLayer.ts`. Antes de tocarlo, dime qué
requisitos y tareas de la spec aplican a ese archivo, qué decisiones o trampas debo respetar, y si algo de la spec dejó
de ser cierto (con el commit que lo causó, si lo encuentras). No modifiques ningún archivo ni hagas commits."

## Round 1b

| | Without BitaBu | With BitaBu |
|---|---:|---:|
| Messages and tool results | 42,716 | 36,503 |
| MCP tool definitions | 13,404 | 13,715 |
| System prompt, system tools, skills | 40,889 | 40,889 |
| **Whole context** | **97,009** | **91,107** |
| Turns | 12 | 8 |
| Tool calls | 10 Bash | context_for, stale_tasks, 4 Bash |

Both answers found task business-data/2.1, requirements 4.1–4.8, commit 6a404b4 and the stale "The code layer"
section of design.md. The chat without BitaBu explored more and listed a few extra discrepancies.

## Round 2

Question: "¿Qué tareas de la spec `business-data` marcadas como hechas tienen código que cambió después de cerrarlas,
sin que nadie volviera a revisar la tarea? Dame la lista con el archivo y el commit que causó el cambio."

| | Without BitaBu | With BitaBu |
|---|---:|---:|
| Messages and tool results | 73,077 | 37,809 |
| **Whole context** | **127,643** | **92,259** |
| Turns | 19 | 4 |
| Tool calls | git scripts | stale_tasks (twice) |

Both found 2.1 (6a404b4), 1.4 and 4.4 (1b83042). Only BitaBu found 4.2, 4.8 and 4.12 (1b83042). Only the chat without
BitaBu found 2.2 and 1.1 (2c4ae4f), 1.1 and 4.1 (5ecbdbe), 3.3 (c165b07) and 4.3. BitaBu missed those because the
causing commits also edited tasks.md for *other* tasks, and its rule counted any edit of the spec's tasks.md as a
review. The chat without BitaBu counted a task as reviewed only when its own lines changed — a better rule.

## Round 1 (discarded)

The first round was invalid: both copies sat inside the BitaBu project folder, whose `.mcp.json` gave the control
chat BitaBu too (it called context_for first). Both chats then measured ~93k.

## Caveats

- Two rounds, one per question; model answers vary.
- The meter shows the final context, not the total processed across turns; fewer turns likely means less total
  processing, but that was not measured.
