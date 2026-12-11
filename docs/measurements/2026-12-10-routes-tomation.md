# The likely files of a new task — tomation at `563c2fe`, 2026-12-10

When a task names no file yet, its brief lists the files that done tasks with similar words changed
(`brief.similar_files`: a Relate full-text index on the tasks, Cypher's `SEARCH`, then those tasks' `IMPLEMENTED_IN`).
This measures how often those suggestions hold the files the task really took, against a plain baseline. No agent
runs: it replays the history of a public repository, task by task, with the graph BitaBu builds. Anyone can run it
again with [`scripts/measure_routes.py`](../../scripts/measure_routes.py); the result of every task is in
[`2026-12-10-routes-tomation/`](2026-12-10-routes-tomation/).

## Setup

- **Repository:** [facka/tomation](https://github.com/facka/tomation) at `563c2fe`, MIT, the same commit as the
  [measurement of 2026-12-09](2026-12-09-tomation.md): 42 specs, 566 commits, 773 done tasks with a completion commit.
- **Which tasks:** every done task whose routes (the brief's rule: the files it names, and the files of its completion
  commit when ticked with three tasks or fewer) hold at least one code file: 413 tasks. The other 360 have only
  Markdown or text routes.
- **As if it named no file:** the task's words are taken from its title and text with every path, file name and
  backticked span removed, and without its `_Requirements: …_` line.
- **Only the past counts:** for each task, only tasks done before its completion commit can be suggested, and the
  baseline only counts commits before it.
- **BitaBu:** the first 10 files `similar_files` returns (and 5, in the last row).
- **Baseline:** the 10 (or 5) code files changed in the most commits before that same commit.
- **Scored:** recall, the share of the task's code routes among the suggestions; and a hit, at least one of them.
- **Other specs only:** the harder case of the first task of a new spec. Files suggested only by tasks of the task's own
  spec are dropped before keeping 10.

## Result

| Suggestions | | Baseline: most changed files | BitaBu: done tasks with similar words |
|---|---|---:|---:|
| 10 files | Recall (mean) | 33.0% | **50.0%** |
| | At least one right | 40.9% | **59.8%** |
| 10 files, other specs only | Recall (mean) | 33.0% | **46.3%** |
| | At least one right | 40.9% | **54.5%** |
| 5 files | Recall (mean) | 20.2% | **42.7%** |
| | At least one right | 25.4% | **51.8%** |

Median recall with 10 files: 0.5 with BitaBu, 0 for the baseline. BitaBu suggested nothing for 18 of the 413 tasks
(51 with other specs only); those count as misses. The advantage holds in both halves of the history (recall 48% against
35% in the first half of the tasks by date, 52% against 31% in the second).

## Limits

- **Today's text:** a task's text and its mentions are read at `563c2fe`; both could have changed after it was ticked.
- **One repository:** tomation was chosen for the measurement of 2026-12-09 (the most specs and tasks among 14 public
  repositories with specs); other repositories may give other numbers.
- **The routes are BitaBu's own rule,** so a file a task changed without naming it, in a commit shared by more than
  three tasks, is not counted as one of its files.
- **Words, not meaning:** the index matches words (singular and plural joined by BitaBu); a task described with other
  words finds nothing.

## To repeat it

```sh
git clone https://github.com/facka/tomation && cd tomation && git checkout 563c2fe
bitabu build
python <bitabu>/scripts/measure_routes.py . --json all-10.json
python <bitabu>/scripts/measure_routes.py . --other-specs --json other-specs-10.json
python <bitabu>/scripts/measure_routes.py . --limit 5 --json all-5.json
```
