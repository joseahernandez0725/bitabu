# Empirical measurement — contentbu at `a1ed652`, 2026-12-01

The same question asked in two fresh Claude Code chats, on two identical copies of the sample repository (same commit),
one with BitaBu and one without. Numbers are read from the app's usage meter at the end of each chat, not asked to the
agent. Model `claude-opus-5-5`, same settings in both chats.

Sample repo: ContentBu at commit `a1ed652`, the author's earlier project, which is private. The mechanics are
reproducible with `bitabu demo`; the token numbers are not, since they depend on that repository.

## Setup

- Copies outside any folder with BitaBu configuration: `D:\Proyectos\medicion\contentbu-control` (nothing added) and
  `D:\Proyectos\medicion\contentbu-bitabu` (graph built with `bitabu build`, hooks with `bitabu hooks install`, and a
  `.mcp.json` that runs `bitabu mcp`). Both at `a1ed652` with a clean git status.
- Isolation checked in every round: the chat without BitaBu never called a BitaBu tool, and its MCP tool definitions
  weigh less (13,404 tokens against 13,715; the difference is the `bitabu` server).
- Each chat was told only to answer the question, change nothing, and use whatever it finds useful.

## Round 1b — before editing a file

Question: *"Voy a modificar `apps/contentbu/private-capture/src/transactions/codeLayer.ts`. Antes de tocarlo, dime qué
requisitos y tareas de la spec aplican a ese archivo, qué decisiones o trampas debo respetar, y si algo de la spec dejó
de ser cierto (con el commit que lo causó, si lo encuentras). No modifiques ningún archivo ni hagas commits."*

| | Without BitaBu | With BitaBu |
|---|---:|---:|
| Messages and tool results | 42,716 | 36,503 (−15%) |
| MCP tool definitions | 13,404 | 13,715 |
| System prompt, system tools, skills | 40,889 | 40,889 |
| **Whole context** | **97,009** | **91,107 (−6%)** |
| Turns | 12 | 8 |
| Tool calls | 10 `Bash` | `context_for`, `stale_tasks`, 4 `Bash` |

Quality: both found task `business-data/2.1`, requirements 4.1–4.8, commit `6a404b4` and the stale "The code layer"
section of `design.md`. The chat without BitaBu explored more and listed a few extra discrepancies.

## Round 2 — which done tasks went stale

Question: *"¿Qué tareas de la spec `business-data` marcadas como hechas tienen código que cambió después de cerrarlas,
sin que nadie volviera a revisar la tarea? Dame la lista con, para cada tarea, el archivo y el commit que causó el
cambio. No modifiques ningún archivo ni hagas commits."*

| | Without BitaBu | With BitaBu |
|---|---:|---:|
| Messages and tool results | 73,077 | 37,809 (−48%) |
| **Whole context** | **127,643** | **92,259 (−28%)** |
| Turns | 19 | 4 |
| Tool calls | git scripts (one hung and was restarted) | `stale_tasks` twice |

Quality, task by task:

| Task (causing commit) | With BitaBu | Without BitaBu |
|---|:-:|:-:|
| 2.1 (`6a404b4`), 1.4 and 4.4 (`1b83042`) | yes | yes |
| 4.2, 4.8, 4.12 (`1b83042`, `page/transactions.ts`) | yes | no |
| 2.2 `merchantKey.ts` and 1.1 `money.ts` (`2c4ae4f`) | no | yes |
| 1.1 and 4.1 `payload.ts` (`5ecbdbe`), 3.3 (`c165b07`), 4.3 | no | yes |

BitaBu missed its share because the causing commits also edited `tasks.md` for **other** tasks (5, 6, 6A and 8), and
its rule counted any edit of the spec's `tasks.md` as a review of every task in it. The chat without BitaBu counted a
task as reviewed only when its own lines changed — a better rule, adopted as the next fix.

## Round 2b — the same question after the fix

The fix: BitaBu now records, for each commit that edits a `tasks.md`, which tasks' own lines it changed
(`(:Commit)-[:REVISITED]->(:Task)`), and a task is stale only if no commit revisited it at or after the change. The
graph of the BitaBu copy was rebuilt and a fresh chat asked the same question word for word. The chat without BitaBu
was not run again: its copy and its answer do not depend on the fix.

| | Without BitaBu (round 2) | With BitaBu, before (round 2) | **With BitaBu, fixed (round 2b)** |
|---|---:|---:|---:|
| Messages and tool results | 73,077 | 37,809 | **28,136 (−62%)** |
| **Whole context** | **127,643** | 92,259 | **82,586 (−35%)** |
| Turns | 19 | 4 | **3** |
| Tasks reported | 8 | 6 | **19** |

Recall: the 19 tasks include everything either chat found in round 2 except task 4.3. The 9 tasks neither chat listed as
"not reviewed" (3.1, 3.4, 4.10, 4.13, 6A.1, 6A.2, 6A.3, 6A.5, 7.2) are a grey zone: their code changed and their own
text did not, but several of those changes were written down under *another* task of the same spec (the chat without
BitaBu listed 3.4, 4.1 and 6A as "changed inside another task, original text now out of date", and set 3.1 and 7.2
aside). BitaBu reports them; the person decides. The answer also showed that the text answer lists at most three files
per task ("2 more files" without names), which the agent pointed out.

## Round 1 (discarded)

The first round was invalid: both copies sat inside the BitaBu project folder, whose `.mcp.json` also gave the control
chat the BitaBu tools (its first call was `context_for`). Both chats measured about 93,000 tokens. Lesson: an
`.mcp.json` in a parent folder reaches chats opened in its subfolders.

## Conclusions

- The saving depends on the question. When BitaBu answers it directly (stale tasks), the agent used 3 turns instead
  of 19 and 35% less context after the fix, and found more. When the agent still needs to read the code (before
  editing a file), the saving is small (6%), though it got there in a third fewer turns.
- About 54,000 tokens of every chat are fixed (system prompt, tools, skills); BitaBu does not touch them.
- An earlier estimate of "42× fewer tokens per file" (characters ÷ 4, `bitabu measure`) is an upper bound for one file,
  not what happens in a real chat; it is presented as such.
- Measuring with real agents found a real weakness (the "reviewed" rule) that tests and estimates had not.

## Caveats

- One run per question; model answers vary between runs.
- The meter shows the final context window, not the total processed across turns. Fewer turns likely means less total
  processing, but that was not measured.

## Reproduce

1. Clone the repository twice at the same commit, outside any folder with a `.mcp.json` or BitaBu hooks.
2. In one copy: `bitabu build`, `bitabu hooks install`, and a `.mcp.json` with `{"mcpServers": {"bitabu":
   {"command": "bitabu", "args": ["--repo", "<that copy>", "mcp"]}}}`.
3. Open a fresh chat in each copy with the same model and settings, ask the same question word for word.
4. Check that the chat without BitaBu called no BitaBu tool, then read each chat's usage meter.
