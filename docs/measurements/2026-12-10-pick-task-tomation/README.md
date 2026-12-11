# Which open task to take next: tomation, 2026-12-10

A new question for [`scripts/measure_agents.py`](../../scripts/measure_agents.py), asked after BitaBu 0.4.0 added
`free_tasks` (stage 28): 5 fresh Claude Code chats (`claude-opus-5-5`, Claude Code 2.1.345) on each of two copies of
[facka/tomation](https://github.com/facka/tomation) at `563c2fe` (MIT, 42 specs), one with BitaBu (graph, hooks and MCP
tools, built with this commit's code) and one with nothing; the copies alternate which runs first. Measured on
2026-12-10 between 22:00 and 22:30 PST, on Windows. Every run's data is in [`runs.json`](runs.json).

The question (`pick-task` in [`measure_agents_expected.json`](../../scripts/measure_agents_expected.json)):

> I want to start one open task of this repository's specs now, while other chats may be working on the project too.
> Pick the one task you would take next: it must not be done yet, it should say which files it changes, and nothing
> else in progress should be about to change those files. Tell me which task, its files, and why. […]

## Result

### pick-task: which open task to take next

Median (lowest–highest) over the runs. Runs with a problem: none.

- **Same answer quality:** all 10 chats named a task that is really open (precision 100% in both). Recall is
  meaningless here (the question asks for one task out of 490 open ones).
- **Cheaper with BitaBu:** 54% fewer input tokens processed over the whole chat, 47% smaller final context, 42% fewer
  output tokens, half the cost and 41% less time (35 s against 59 s, medians). Turns: 14 against 18, with overlapping
  ranges, so the turn count alone is not a clear difference.

## What the chats did

- **With BitaBu, every run:** loaded the tools with ToolSearch, called `free_tasks` once and `claims` once, then
  `spec_item` (2 to 5 times) and a few Grep/Glob calls to check the chosen task's files. They chose
  `component-object-model/1.3` (3 runs) or `element-navigate-method/1.3` (2 runs), both in `free_tasks`' first 20.
- **Without BitaBu:** read the `tasks.md` files with Bash, Grep and Read (12 to 21 tool calls) and chose
  `assert-that/7.1` (3 runs), `element-navigate-method/2.2` and `local-task-invocation/6.1`. All open tasks.

## Limits

- **No other chat was working in either copy,** so `free_tasks` found nothing in the way; the saving comes from one
  call listing the open tasks with their files instead of reading 42 `tasks.md` files. A test with a chat holding a file
  would favour BitaBu even more, and the copy without BitaBu cannot see other chats at all, so it was not run.
- **`free_tasks` has no spec filter:** it lists the first 20 of the repository's 490 open tasks, so on a large
  repository the agent sees only part of the list. That may be why the BitaBu chats chose among few tasks.
- **The expected list** was taken from BitaBu's own spec parser (71 open tasks that name existing files); the three
  control choices outside it (`assert-that/7.1` names a directory, `element-navigate-method/2.2` a test file that does
  not exist yet) are still open tasks, so they count as right. Precision does not depend on that split.
- **5 runs per copy, one repository, one model.** The numbers are medians with their range, not the best run.
- To repeat it: `python scripts/measure_agents.py setup --workdir <dir>`, then
  `run --workdir <dir> --runs 5 --questions pick-task` and `report`.
