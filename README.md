# BitaBu

[![CI](https://github.com/joseahernandez0725/bitabu/actions/workflows/ci.yml/badge.svg)](https://github.com/joseahernandez0725/bitabu/actions/workflows/ci.yml)
[![License: Apache-2.0](https://img.shields.io/badge/license-Apache--2.0-blue.svg)](LICENSE)

**Coordinates AI chats, people and agents working in parallel on one project, with a logbook checked against the code.**

Same question, same public repository, 5 runs each: to find the done tasks whose code changed, an agent with BitaBu
takes 5 turns and 22 seconds and finds them at least as reliably; without it, 10 turns and 77 seconds
([Results](#results)).

**For judges, 60 seconds, nothing to install:** (1) [the demo view](https://joseahernandez0725.github.io/bitabu/demo.html#all),
with the stale task in red; (2) [the four Cypher queries of this README running in Relate in your browser](https://joseahernandez0725.github.io/bitabu/cypher.html);
(3) [the 2-minute video](https://youtu.be/cm3wd_S-DqA). Then [Try it in 2 minutes](#try-it-in-2-minutes) runs it on
your machine.

![How BitaBu works, in half a minute on the demo: a ticked task whose code changed later; bitabu demo builds the graph; bitabu stale names the task and the commit; before an edit, context_for gives the file's pitfall and who knows it; the view shows two people, their stages and the stale task in red](docs/img/how-it-works.gif)

For developers who build with AI agents: one person with several chats at once, or a team on several computers. When
several chats work on one repository, two of them edit the same file, the spec falls behind the code, and a decision
stays in the chat that took it. BitaBu coordinates that work: it tells every chat, every person and every agent who
works on what, what no longer matches the code, and what to know before editing a file. It works from the project's
logbook (its spec and docs, its decisions and pitfalls, its stages), kept in the repository and checked against the
code in a [Relate](https://relatedb.ai/) graph.

- **In parallel, each on its own task.** Chats on one machine share a board. Before taking a task, `free_tasks` lists
  the open ones with what each would run into right now, in one Cypher query over the history and the live board.
  Each takes a task with its brief (its files, when it is done, what to read first) and checks it with `verify` before
  calling it done. The brief also warns of a clash the board alone cannot see: a file that usually changes with the
  task's files, from the history in the graph, held by another chat. Editing a file another chat holds stops once and
  asks you first. People on their own computers share the plan and the log through git, not in real time. Claude Code,
  Gemini CLI and Codex join the same board; any agent that speaks MCP gets the tools.
- **Up to date with the code.** It tells you which done tasks and which docs no longer match the code, with the commit
  that did it, and an agent proposes the new wording for you to approve.
- **Less searching, fewer tokens.** Before an agent edits a file, one call (`context_for`) gives it that file's tasks,
  requirements, decisions and pitfalls, and another (`stale_tasks`) gives it the stale tasks, instead of searching
  with git call after call. Measured on a public repository, 5 runs per question in real Claude Code chats: half the
  turns, half the input tokens and a third of the time to find the stale tasks; a third fewer input tokens before
  editing a file ([Results](#results)).
- **The person decides.** The agent proposes, the code verifies, the person approves: decisions, pitfalls and spec
  changes are born proposed, and none is confirmed or applied over MCP. Closing a stage drafts its document from the
  log and git.
- **Relationships that answer the question.** Relate's `git-to-graph` extension writes the history; BitaBu adds the
  spec, the docs and the log, joined by file path. "A done task whose code changed and that nobody reviewed since" is
  one Cypher pattern: a path of relationships plus something missing
  ([Why a graph](#why-a-graph-and-why-relate)).

BitaBu was built with BitaBu from the first day, by chats on two machines (Windows and Linux); its logbook has more
than 190 entries and more than 45 stage documents. More than 200 tests run in CI on every push. It runs on your
machine with Python, git and Relate.

[Try it in 2 minutes](#try-it-in-2-minutes) · [Explore the view in your browser](https://joseahernandez0725.github.io/bitabu/) ·
**Demo video (2 min):** [BitaBu on YouTube](https://youtu.be/cm3wd_S-DqA)

### For the judges

| Criterion | Where to look |
|---|---|
| Relate & connected context | [Why a graph](#why-a-graph-and-why-relate): why coordination needs a graph, four queries with their output, and the schema; [How it uses Relate](#how-it-uses-relate); the saved store in [`examples/demo-graph/`](examples/demo-graph/); [the queries in your browser](https://joseahernandez0725.github.io/bitabu/cypher.html) |
| Functionality | [Try it in 2 minutes](#try-it-in-2-minutes); CI on Linux, macOS and Windows; [Tests](#tests) |
| Usefulness | [Results](#results): measured with real agents on a public repository |
| Documentation | This README; every stage of the work in [`docs/stages/`](docs/stages/), and the log in [`.worklog/`](.worklog/) |
| Creativity | [Coordinate](#coordinate-parallel-chats-that-see-each-other): chats that see each other, a brief per task, and a stop before editing a file another chat holds |

## Try it in 2 minutes

[![Open in GitHub Codespaces](https://github.com/codespaces/badge.svg)](https://codespaces.new/joseahernandez0725/bitabu)

Nothing to install: the Codespace sets up Relate, its `git-to-graph` extension and BitaBu when it is created (a few
minutes the first time); then run the lines from `bitabu demo` on in its terminal. On your own machine, it needs
Python 3.10+ and git. On macOS and Linux these lines install the rest; on Windows, install Relate as in
[Install](#install) and skip the first three. `bitabu demo` creates a small invented repository (one made-up bakery,
two invented people on two machines, fixed dates, no network) and builds its graph:

```sh
curl -sSfL https://relatedb.ai/install.sh | bash      # Relate (Windows: see Install)
export PATH="$HOME/.local/bin:$PATH"                  # where the installer puts relate, for this terminal
relate extension install git-to-graph
git clone https://github.com/joseahernandez0725/bitabu && cd bitabu
python3 -m venv .venv && . .venv/bin/activate         # Windows: python -m venv .venv; .venv\Scripts\activate
pip install -e .
bitabu demo                 # creates ./bitabu-demo
cd bitabu-demo
bitabu stale                # task 2 is stale: its code changed, its spec lines did not
bitabu stale --docs         # docs/payments.md and the design spec are stale
bitabu context src/payments.py
bitabu claim "Receipts" src/receipts.py    # then, in a second terminal: bitabu claims
bitabu stage close          # drafts the stage document from the log and git
```

What `bitabu stale` answers there (the commit ids are the same on every machine):

```text
1 done task whose code changed after it was ticked. Paths are relative to the repository root.

Commits that left the most tasks unreviewed:
- 4575df5 2026-11-06 "payments: optional tip added to the charge": 1 task

Tasks whose own lines changed (1):

- checkout/2 — Card payments in `src/payments.py`
  done in 7859db0 (2026-11-04); covers checkout/2.1, checkout/2.2
  src/payments.py: changed in 4575df5 2026-11-06 "payments: optional tip added to the charge"; 2 of the task's 6 lines changed
```

Task 4 changed too, but the same commit revised the task's own lines in the spec, so it is not reported. Tasks are
listed by how serious the later change is: `bitabu build` asks `git blame` which lines of the file the task's work
wrote, and whether later commits changed those lines or only other parts of the file (spacing and lines moved around
do not count).

## How it uses Relate

- **Mode: directory.** Each repository gets one Relate directory store, in `.bitabu/graph`, rebuilt by `bitabu build`.
- **Why a directory store:** several chats query the graph at once (each MCP call opens it with `--read-only`) while
  `bitabu build` or the live view rewrites it; a single `.rl` file refuses every other process while a writer holds it.
- **What the graph models:** Relate's `git-to-graph` writes the history (`Commit`, `File`, `Person`, `TOUCHED`,
  `AUTHORED`, `CO_CHANGED`); BitaBu adds the spec, the docs, the log and the stages, joined to the history by file
  path. The schema and four queries with their output are in [Why a graph](#why-a-graph-and-why-relate).

| Relate | Where BitaBu uses it |
|---|---|
| A directory store, read by several chats while one process writes | `src/bitabu/relate_client.py` (`Relate`), `src/bitabu/build.py` |
| Its MCP server, as BitaBu's only channel to the graph | `src/bitabu/relate_client.py` |
| The official `git-to-graph` extension | `src/bitabu/build.py` (`run_official`) |
| Cypher: `EXISTS` subqueries, variable-length paths, lists of maps as parameters | `src/bitabu/queries.py`, `src/bitabu/brief.py` |
| Range and full-text indexes | `src/bitabu/gitimport.py`, `src/bitabu/specs.py`, `src/bitabu/worklog.py` |
| Full-text `SEARCH` | `queries.search_log`, `brief.similar_files` |
| The live board as a query parameter | `queries.free_tasks` |
| The WebAssembly build | `pages/cypher.html` |

## Where the data lives

The demo's graph is saved in this repository, in [`examples/demo-graph/`](examples/demo-graph/): a Relate directory
store with the 65 nodes and 297 relationships that `bitabu demo` builds. Open it without building anything, with
Relate alone or with BitaBu, from the repository's root:

```sh
relate query -d examples/demo-graph --read-only "MATCH (n) RETURN labels(n)[0] AS label, count(*) AS n ORDER BY label"
bitabu --graph examples/demo-graph stale
```

The saved store needs **Relate 1.6 or newer**, the version the installer gives today: Relate 1.5 refuses it with
`unsupported snapshot version 9`. Check with `relate --version`; if it is older, run the installer again
(`curl -sSfL https://relatedb.ai/install.sh | bash`; on Windows, as in [Install](#install)). `bitabu demo` builds its own
graph, so it works with either version.

In your own project the graph is `.bitabu/graph/`, and it is not committed: it is derived from the repository, so every machine rebuilds it with `bitabu build`, while the log it is
built from is committed in `.worklog/`. `python scripts/save_demo_graph.py` rewrites the saved copy, and a test checks
that it holds the same graph as a fresh `bitabu demo` and answers the queries below.

## See it

![The demo's graph: project, two teams on two machines, three stages, the stale task in red with a lilac line to each of its two stages, and each stage's commits](docs/img/graph.png)

*The view is a tree; every panel is a multi-hop graph query, and the chats come live from the board.*

```sh
bitabu graph --html       # writes .bitabu/graph.html: one file, opens with a double click, no network
bitabu graph --serve      # the same view live on http://127.0.0.1:8770, refreshed every 5 s
```

Published on every push to `main`, nothing to install: [the demo](https://joseahernandez0725.github.io/bitabu/demo.html#all)
and [BitaBu itself](https://joseahernandez0725.github.io/bitabu/bitabu.html), with its stages and its real log. The
view needs a browser with WebGL.

**Ask the graph in your browser:** [the demo's graph in Cypher](https://joseahernandez0725.github.io/bitabu/cypher.html).
The four queries of [Why a graph](#why-a-graph-and-why-relate) run on the saved demo store in Relate's WebAssembly
build, with nothing to install, and you can write your own.

**On your own repository:** [try it](https://joseahernandez0725.github.io/bitabu/try.html) with any public GitHub
repository that keeps `tasks.md` files. Your browser reads one spec from GitHub and lists its stale tasks, file by file;
the command also judges the task's own lines.

Project, teams (amber; bright while they act), stages, tasks and each stage's commits, top to bottom; the stale task
is red, and a task that sits in two stages has two lilac lines up. Click a stage or a team to open it, a task to see
why it is stale and which decisions and pitfalls apply, the project for the log, "Commits" for each commit's effect;
search a task or stage to fly to it. Three buttons change the view: 3D to explore, 2.5D to read one part (stages
around a cylinder that turns sideways; what faces you is bright and the back fades), 2D for a top view with the
project in the centre. With `--serve`, a task someone claims gets a ring that pulses while that chat is
active, teams show their last activity, and changes arrive as a short notice. On this machine that is real time;
chats on other machines show up when they push and you pull. The view is read-only (`graph.html#all` opens
everything with every name).

## Why a graph (and why Relate)

Coordination is managing the dependencies between activities
([Malone and Crowston, 1994](https://doi.org/10.1145/174666.174668)). BitaBu handles four kinds of dependency they
describe:

- **A shared resource:** a file two chats want at once. The board says who holds it.
- **One activity uses what another produced:** a done task, or a doc, whose code a later commit changed
  (`COMPLETED_IN`, `IMPLEMENTED_IN`, `LAST_CHANGED_IN`, `TOUCHED`, `REVISITED`), and the hand-overs in the log.
- **Changes that have to happen together:** files that usually change in the same commit (`CO_CHANGED`), held by
  different chats.
- **A goal and its parts:** a spec, its tasks and subtasks, the requirements they cover, and the stages that group the
  work (`HAS_TASK`, `SUBTASK_OF`, `COVERS`, `IN_STAGE`).

Dependencies are relationships, so BitaBu keeps them in a graph and asks about them in Cypher. The one exception is
the board of who holds which file right now: it stays a small file, as explained below; `free_tasks` passes it to a
Cypher query as a parameter.

BitaBu's questions are a few hops long and often ask for something that is *not* there (no later review, no newer
doc). Here are four, as the Cypher BitaBu runs, on the demo above. Run them inside `bitabu-demo`; the output is what
they print there.

**1. "What changed under my feet?"** Done tasks whose code changed later, with no commit revising the task's own lines
since then.

```sh
bitabu query "MATCH (t:Task)-[:COMPLETED_IN]->(done:Commit), (t)-[:IMPLEMENTED_IN]->(f:File)<-[:TOUCHED]-(later:Commit)
WHERE later.authored_at > done.authored_at
  AND NOT EXISTS { MATCH (rev:Commit)-[:REVISITED]->(t) WHERE rev.authored_at >= later.authored_at }
RETURN t.key AS task, f.path AS file, later.subject AS changed_by"
```

```text
{"task": "checkout/2", "file": "bitabu-demo/src/payments.py", "changed_by": "payments: optional tip added to the charge"}
```

Without the `REVISITED` condition the same query also returns `checkout/4` — a false alarm, since that commit revised
the task. `REVISITED` is a relationship BitaBu derives from which lines of `tasks.md` each commit changed.

**2. "What do I need to know before touching this file?"** From the file to the tasks it implements, their
requirements, and the decisions and pitfalls in force on it.

```sh
bitabu query "MATCH (f:File {path: 'bitabu-demo/src/payments.py'})<-[:IMPLEMENTED_IN]-(t:Task)-[:COVERS]->(r:Requirement)
OPTIONAL MATCH (e:Entry)-[:AFFECTS]->(f) WHERE e.current
RETURN t.key AS task, collect(DISTINCT r.text) AS requirements, collect(DISTINCT e.title) AS read_first"
```

```text
{"task": "checkout/2", "requirements": ["THE payment SHALL never store the card number.", "THE payment SHALL charge the cart total once."], "read_first": ["Never round before tax: add tax to the subtotal, then round once."]}
```

**3. "Which docs went stale, and which commit did it?"** A doc, the files it mentions, and the commits that changed
them after the doc's last edit.

```sh
bitabu query "MATCH (d:Doc {kind: 'doc'})-[:LAST_CHANGED_IN]->(last:Commit),
      (d)-[:MENTIONS]->(f:File)<-[:TOUCHED]-(c:Commit)
WHERE c.authored_at > last.authored_at
RETURN d.path AS doc, f.path AS file, c.subject AS changed_by"
```

```text
{"doc": "bitabu-demo/docs/payments.md", "file": "bitabu-demo/src/payments.py", "changed_by": "payments: optional tip added to the charge"}
```

**4. "In which stage did this task go stale, who worked there, and what did they record?"** From the task to the
commit that left it stale, its stage, the team that opened the stage, and the decisions and pitfalls recorded in it.

```sh
bitabu query "MATCH (t:Task {key: 'checkout/2'})<-[:LEFT_STALE]-(c:Commit)-[:IN_STAGE]->(s:Stage)
MATCH (s)-[:ON_MACHINE]->(m:Machine), (s)-[:ADDED_IN]->(:Commit)<-[:AUTHORED]-(p:Person)
OPTIONAL MATCH (e:Entry)-[:PART_OF]->(s) WHERE e.type IN ['decision', 'pitfall'] AND e.current
RETURN c.subject AS left_stale_by, s.stage AS stage, p.name + ' @ ' + m.name AS team, collect(e.title) AS recorded_there"
```

```text
{"left_stale_by": "payments: optional tip added to the charge", "stage": "STAGE_02", "team": "Demo Author @ demo-laptop", "recorded_there": ["Refunds go back to the original payment, never to cash."]}
```

A stage is the log entry that opened it. `bitabu build` writes which commits belong to it (`IN_STAGE`, from the commit
that opened it to the one that closed it), which tasks it revisited or left stale, and the machine in its id; the view
reads its stages, teams and commits from these relations.

![BitaBu's graph schema: Relate's git-to-graph writes Person, Commit and File with AUTHORED, TOUCHED and CO_CHANGED; BitaBu adds Spec, Requirement, Task, Doc, the log's entries, stages and machines, joined to them by the file path](docs/img/schema.svg)

**What Relate provides and what BitaBu adds.** Relate is the embedded graph database (one process, Cypher, an MCP
server that BitaBu talks to), and its official `git-to-graph` extension writes the git half: `Commit`, `File`,
`Person`, `TOUCHED`, `AUTHORED`, `CO_CHANGED`. BitaBu adds the other half — `Spec`, `Requirement`, `Task`, `Doc`,
`MENTIONS`, `COMPLETED_IN`, `IMPLEMENTED_IN`, `REVISITED`, the log's `Decision`, `Pitfall`, `Stage`, `Handover` and
`Change` with `AFFECTS` and `SUPERSEDES`, `RENAMED_TO`, and the stages' `IN_STAGE`, `LEFT_STALE`, `PART_OF`,
`ADDED_IN` and `ON_MACHINE` to a `Machine` — joined to Relate's half by the file path. The same
questions could be written in SQL, but as recursive joins and anti-joins; here each is one pattern.

**What goes in git and what does not.** The graph is derived: every machine rebuilds it from the repository, and it is
never committed. The log is not derivable (why a decision was taken), so it lives in git as one Markdown file per entry,
which merges cleanly; Relate's own Markdown mode was tried first and conflicted in git on its per-label `index.md`,
`log.md` and `manifest.json`. The graph is a Relate directory store, so chats can read it with `--read-only`
while one process writes; a single `.rl` file refuses every other process while a writer holds it. The hooks never open
the graph: they read git, the log and the board, so they stay fast on every edit.
The board of chats and claims is the one piece outside the graph: many short-lived hooks write it at once, and a Relate
store admits one writer, so it is a small file in the git common directory.

## Results

Measured on 2026-12-09 with real agents, and repeatable: each question asked 5 times in fresh Claude Code chats
(`claude-opus-5-5`) on two identical copies of a public repository, [facka/tomation](https://github.com/facka/tomation)
at `563c2fe` (MIT, 42 specs), one with BitaBu and one without. Turns and tokens come from Claude Code's own JSON output,
and each answer is scored against a list of the right tasks made by hand. Median (lowest–highest):

| Question | | Without BitaBu | With BitaBu |
|---|---|---:|---:|
| "Which done tasks have code that changed after?" | Turns | 10 (9–14) | **5 (5–7)** |
| | Input tokens, whole chat | 357,595 | **177,802 (−50%)** |
| | Seconds | 77 | **22** |
| | Tasks found (of 10) | 10 in 3 of 5 runs | 10 in 4 of 5 runs |
| "What applies to this file before I change it?" | Turns | 12 (9–14) | 11 (9–15) |
| | Input tokens, whole chat | 466,540 | **296,352 (−36%)** |
| | Seconds | 63 | **45** |
| | Tasks found (of 6) | all, every run | all, every run |

When BitaBu answers the question itself, the chat takes half the turns and a third of the time; when the agent still
reads the code to check, it saves a third of the input tokens but not turns. The context at the end of a chat is about
the same in both (system prompt and tools are fixed); the saving is in what is read along the way. To repeat it:
`python scripts/measure_agents.py setup`, `run` and `report` ([`scripts/measure_agents.py`](scripts/measure_agents.py)).
Setup, every run's data, the hand-made lists and the caveats:
[`docs/measurements/2026-12-09-tomation.md`](docs/measurements/2026-12-09-tomation.md). The first measurement, one run
per question on a private repository, is kept as history in [`docs/measurements/`](docs/measurements/).

**The likely files of a new task,** measured on 2026-12-10 on the same repository and commit by replaying its history:
for 413 done tasks with code files, their words taken without any file name, the brief's first 10 suggestions held
50.0% of each task's files on average, against 33.0% for the 10 files that had changed most (counting only what came
before each task); 46.3% when only other specs' tasks count, as for the first task of a new spec. With 5 suggestions,
42.7% against 20.2%. To repeat it: `python scripts/measure_routes.py <repo>`; details and limits in
[`docs/measurements/2026-12-10-routes-tomation.md`](docs/measurements/2026-12-10-routes-tomation.md).

**Which open task to take next,** measured on 2026-12-10 with the same method as the table above (5 fresh Claude Code
chats per copy of the same repository): every chat, with and without BitaBu, named a task that was really open; with
BitaBu, which answers it with one `free_tasks` call, the chat processed 54% fewer input tokens (228,086 against
499,360), cost half and took 35 seconds against 59 (medians). Nobody else was working in either copy, so this measures
the reading saved, not the clashes avoided; details and limits in
[`docs/measurements/2026-12-10-pick-task-tomation/`](docs/measurements/2026-12-10-pick-task-tomation/README.md).

**How right the warnings are,** read on 2026-12-31 in 17 public repositories with specs: 799 stale tasks. Of 47
warnings sampled among those whose own lines changed, 12 (26%) were tasks whose text no longer said what the code does,
23 (49%) still held after a real change, and 12 (26%) were only imports, renames or formatting. The labels are
Claude's, not a person's; they, the limits and the script to repeat it are in
[`docs/measurements/2026-12-31-warnings.md`](docs/measurements/2026-12-31-warnings.md).

**In a real chat,** with the plugin installed on Windows and the demo: asked to pick a task, a Claude Code chat called
`free_tasks` (both open tasks free on this machine), then `search_log`, which found that the receipts had been handed
over to Sam Rivera on another computer, so it chose the daily report instead and claimed nothing until told to
([STAGE_39](docs/stages/STAGE_39-real-claude-code-chat.md)). The board sees one machine; the log carries the rest.

## How it works

### Plan: a spec that stays true

`bitabu build` derives one graph from the repository: git history, specs in the requirements → design → tasks shape,
every Markdown doc and the files it mentions, the commit that ticked each task, and the files that implement it. The
Markdown files stay the source of truth; the graph is rebuilt on each machine and never committed.

```sh
bitabu stale              # done tasks whose code changed after they were ticked, grouped by the commit that did it
bitabu stale --docs       # docs that mention code changed after the doc was last edited
bitabu whatif             # before committing: what the changes in this checkout would leave stale
bitabu context <file>     # before editing: pitfalls, decisions, tasks, requirements, docs, recent commits, who knows it
```

A task counts as reviewed only when a commit changes its own lines in `tasks.md`. When the code moved on, the spec can
follow, but never on its own: an agent proposes new wording (`propose_spec_change`), with the reason and the evidence
commit, and you decide with `bitabu spec apply <id>` (it edits only that wording, and only if it is still there
exactly) or `bitabu spec reject <id>`.

Not every change makes a task untrue. Spacing, comments and a statement split over more lines do not count as a change
to the task's lines, and a file renamed since is followed under its new name. In a pipeline, `bitabu stale --gate` exits
with 2 when something is stale, 0 when nothing is and 1 when it could not check; a task where only spacing, comments
or the order of lines changed is listed but does not count.

**Before the commit.** `bitabu whatif` adds the uncommitted changes to a throwaway copy of the graph, asks the same
questions and shows the difference: the done tasks and docs to revise in the same commit. `bitabu whatif <files>` asks
before you touch them. The graph itself is not written.

**Does it still hold?** `bitabu stale --rerun` runs again the verification command of each stale task that has one of
its own (`` verify: `…` `` in its lines) and says whether it still passes. A task whose command passes needs its wording
read again; one whose command fails needs its code looked at. Commands run only when you ask.

**The team's own rules.** Each file in `.bitabu-rules/` holds a Cypher query that should return nothing, with a
`// why:` line. `bitabu rules` runs them read-only, and `verify` shows the ones that break. A team writes down what it
agreed on, such as "every acceptance criterion has a task", without touching BitaBu's code. This repository keeps two:

```cypher
// rule: a pitfall names the files it is about
// why: context_for and the stop before an edit show a pitfall only through the files it affects
MATCH (e:Pitfall) WHERE e.current AND NOT EXISTS { MATCH (e)-[:AFFECTS]->(:File) }
RETURN e.id AS item
```

```text
2 rules in .bitabu-rules/, 0 broken (from the last bitabu build).

- every acceptance criterion has a task: holds

- a pitfall names the files it is about: holds
```

### Record: a log of every stage

What cannot be derived from the code — decisions and why, pitfalls, hand-overs, stages — lives in `.worklog/`, one
Markdown file per entry, so two machines never conflict in git. **The agent proposes, the code verifies, the person
approves:** every entry is born `proposed`, there is no confirm tool over MCP, and entries are never edited (a change
of mind is a new entry with `supersedes`).

```sh
bitabu log propose decision "One open period per client" --why "Two confuse the client" --affects src/job.py
bitabu log confirm <id>   # a person's step
bitabu stage close        # 1st run drafts the stage document from the log and git; 2nd run checks it and closes
```

A decision taken after its stage closed needs no new stage: `bitabu log propose decision "…" --why "…" --about STAGE_02`
adds it to that stage, whose document stays as it was. For work with no spec task, `bitabu stage open STAGE_05 "goal"
--routes app/ src/job.py` says which files are in scope, so the edit hook does not stop there.

`bitacora` is an alias of `log`. This repository is documented with its own log from the first day: see
[`.worklog/`](.worklog/README.md) and [`docs/stages/`](docs/stages/).

**Was it already decided?** `bitabu log search "<words>"` (over MCP, `search_log`) finds the decisions, pitfalls and
hand-overs that match, best first, each with its state, and marks the ones a newer entry replaced. A decision about an
idea, with no file, is found too. The log is in a Relate full-text index, searched with Cypher's `SEARCH`; the index
does not join plurals, so each word is also searched in its singular or plural. In the demo:

```text
2 log entries match "refund", best first (from the last bitabu build):
- [decision, confirmed] Refunds go back to the original payment, never to cash. (2026-11-05-demo-laptop-refunds-original-payment)
- [stage, open] STAGE_02 opened on 2026-11-04: Refunds and receipts (2026-11-04-demo-laptop-stage-02-refunds-receipts)
```

### Coordinate: parallel chats that see each other

Several chats can work in the same repository on one machine, ideally one git worktree each. BitaBu keeps a board of
who is working and which files each one holds, shared by every worktree and never committed.

```sh
bitabu hooks install      # Claude Code: session start, before and after an edit or a shell command, session end
bitabu claim checkout/3   # take a spec task: its files, and its brief
bitabu claim "Receipts" src/receipts.py    # or files for a task named in a few words
bitabu claims
bitabu verify             # before saying it is done
bitabu release            # from a terminal: done, its files are released and it leaves the board
```

A chat that starts is told its session id, who else is working and what changed since the last chat on this machine
(`since_last_sync`). Asked again with the chat's session id, `since_last_sync` repeats that summary, with
whatever arrived since. Editing a file makes the chat hold it; if another chat then tries to edit it, that edit is stopped
once with the reason, and goes through if it is made again after you agree: a warning, not a lock. Closing a chat, or
30 minutes of silence, releases its files; a chat quiet for 10 minutes that still holds files is pointed out on the
board first. Chats on other machines learn through git and the log, not in real time.

The first time a chat edits a file with pitfalls or decisions in force, that edit stops once and the reason lists them;
it goes through when the agent makes it again.

**Files changed by a command.** Agents also write with `sed -i`, `>` or a short script. In Claude Code, a command that
names a file it is about to write is stopped once for the same reasons as an edit, before anything runs; so is one that
throws away uncommitted work (`git reset --hard`, `git stash`) while another chat holds a modified file. After any
command, the chat holds the files git says it changed, and it is told if another chat held one of them. The text of a
command is never stored.

**Lost work.** When another chat changed a file after this chat last read it, the next edit stops once and says to read
the file again, also if the other chat has already closed. It goes by the reads and edits the hooks see in the same
checkout, so a change made by hand does not count. Hooks installed before these checks need `bitabu hooks install` once more; Codex has no read tool, so there only its own edits count as having seen the file.

**Taking a task.** A chat that claims a spec task by its key gets a brief, derived and never written by hand: its
routes (the files the task names and the files that implemented it), when it is done (the requirements it covers and
the verification command) and what to read first (the pitfalls and decisions on those files). The brief also lists the
files that usually change together with the task's files, from the commit history, and says which chat holds any of
them. Editing a file outside what the chat took is stopped once too, so it asks you whether the file belongs to the
task.

```text
checkout/2 — Card payments in `src/payments.py` [done] (specs/checkout/tasks.md)
  routes:     src/payments.py
  known by one person: src/payments.py (Demo Author) — ask them before a big change
  done when:
    checkout/2.1: THE payment SHALL charge the cart total once.
    checkout/2.2: THE payment SHALL never store the card number.
    (no verification command: add one to .bitabu-verify, or "verify: `…`" in the task's lines)
  read first:
    - Never round before tax: add tax to the subtotal, then round once. [pitfall]
```

In the demo, while one chat holds `checkout/5`, the brief of `checkout/3` foresees the clash (a warning, never a stop):

```text
  changes with: src/report.py (2 commits together), held by chat 8518ac55 on laptop (checkout/5)
```

**Choosing a task.** `bitabu free` (over MCP, `free_tasks`) lists the open tasks of the spec with what each one would
run into right now: a chat that already took it, a chat that holds one of its files, or a chat that holds a file that
usually changes with them. The board stays a small file: `free_tasks` passes the live claims to its Cypher query as a
parameter, so one query answers with the history in the graph and the chats working at this moment. In the demo,
while that chat holds `checkout/5`:

```text
- checkout/3 — Receipts in `src/receipts.py`: in the way
  its files: src/receipts.py
  src/report.py, which usually changes with its files, is held by chat 8518ac55 on laptop (checkout/5)

- checkout/5 — Daily report in `src/report.py`: taken by chat 8518ac55 on laptop
  its files: src/report.py
```

**A task that names no file yet.** Its brief lists the files that done tasks with similar words changed, and the tasks
they come from, so the chat can claim them and the board can warn. The words are searched in a Relate full-text index
on the tasks; the files come from those tasks' `IMPLEMENTED_IN` relationships. `bitabu routes "<words>"` asks the same
for work that is not in the spec. Nothing is taken for you: the chat or the person chooses. The demo's two open tasks
name their files, so their briefs show no suggestions; the command does:

```text
Files that done tasks with words like "daily report totals" changed, most likely first (from the last bitabu build). Paths are relative to the repository root.
- src/cart.py (like checkout/1)
- src/payments.py (like checkout/2)
```

**Verifying.** `bitabu verify` runs the task's verification command (`` verify: `…` `` in its lines in `tasks.md`, or
the first line of `.bitabu-verify`, committed), then adds what only the graph knows about the files the chat changed:
docs that mention them and were not updated, a done task whose own lines were not revised, and log errors. It reports
and puts the result on the board next to the chat; it does not block anything.

### Several people, each on their own computer

What the others did reaches you through git, with nothing else to host:

- **The log** is one Markdown file per entry, named `<date>-<machine>-<topic>.md`, so two machines never edit the same
  file and git merges it cleanly.
- **The graph** is never committed: each machine rebuilds it with `bitabu build`.
- **A chat that starts** is told what came in since the last chat on that machine: the new commits, decisions,
  pitfalls, spec changes and hand-overs, the stages closed, and what waits for a person's approval.
- **To hand work over** to someone else: `bitabu log propose handover "…" --affects <file>`.
- **To leave a message:** `bitabu send <machine> "…"` and, over there, `bitabu inbox`. They travel in the repository's
  own remote, as empty commits on `refs/bitabu/mail/<machine>`: no branch, no file, no other service, and never your
  e-mail address. Whoever can read the repository can read them, so a text that looks like it holds a key is refused.
  Once either command was used in a clone, a chat there is told of unread messages when it starts and before an edit;
  a message stops nothing, and it is information, never an order or a permission.
- **Who owns what:** `.bitabu-owners` (committed) gives folders, tasks and stage numbers to machines, one `<what>
  <machine>` per line, the last match winning: `specs/ windows`, `checkout/2 linux`, `STAGE_20-39 linux`. `verify` then
  says "waiting for windows to tick it", and `stage open` keeps each machine to its own numbers.
- **Before merging:** `bitabu clashes` lists the lines changed both here and in another worktree or unmerged branch.
- **On a pull request,** a GitHub Action ([`.github/workflows/pr.yml`](.github/workflows/pr.yml)) builds the graph for
  it and keeps one comment up to date: the done tasks and docs the change leaves behind, the pitfalls and decisions on
  its files, the files that usually change with them but are not in it, and who knows them. `bitabu pr --base main`
  prints the same before you open it. The comment never fails the check.
- **In the view,** each person and machine is a team (`Sam Rivera @ sam-desktop`) with its stages and its last activity.

The demo has two: Demo Author on `demo-laptop` hands the receipts over to Sam Rivera on `sam-desktop`, who runs a short
stage of their own (STAGE_02B) while STAGE_02 stays open; `bitabu context src/receipts.py` names them both.
When only one person changed a file in the last 180 days of the history, `context_for` says so, and so do the brief and
the pull request comment: ask them before a big change. With a single person in the repository, it stays quiet.

Only the board stays on one machine: who holds which file right now.

## Commands and MCP tools

| Command | What it does |
|---|---|
| `bitabu demo [folder]` | Creates the invented sample repository and builds its graph |
| `bitabu build` | Rebuilds the graph (official `git-to-graph` on Linux/macOS, built-in importer on Windows) |
| `bitabu stale [--docs] [--rerun] [--gate]` | Tasks or docs that stopped matching the code, with the commit that caused it; `--rerun` runs each stale task's own verification command again; `--gate` exits 2 when something is stale (for CI) |
| `bitabu whatif [files]` | What committing the changes in this checkout, or editing those files, would leave stale |
| `bitabu impact <file> [--hops 3]` | How far a change may reach: the files that change together with it, and with those |
| `bitabu context <file>` | What to know before touching a file, and who knows it |
| `bitabu sync [--peek] [--session <id>]` | What changed since the last chat on this machine; with a session id, that chat's start summary plus what arrived since |
| `bitabu spec show / propose / pending / apply / reject` | Read and change the wording of a requirement or task |
| `bitabu log check / list / search / propose / pending / confirm` | The log (alias `bitacora`); `check` exits 1 on errors and warns of notes that may still say what a decision replaced; `search` finds entries by their words |
| `bitabu stage open / status / close [--commit]` | Stages and their documents, one open per machine; `open` refuses a number used on any branch fetched here or kept for another machine, and `--routes` says what it will touch; `close --commit` commits the document and the log entries only if the stage closed |
| `bitabu send <machine> "…"`, `bitabu inbox [--all] [--peek]` | Messages between machines, through the repository's remote |
| `bitabu clashes` | The lines changed both here and in another worktree or unmerged branch |
| `bitabu claim / release / claims` | The board of parallel chats; `claim <spec>/<n>` takes a task with its brief; a folder (`core/`) covers every file under it |
| `bitabu free [--session <id>]` | The open tasks of the spec, with what each would run into right now |
| `bitabu routes "<words>"` | The files that done tasks with similar words changed: where new work will likely land |
| `bitabu pr [--base <ref>]` | What a branch means for the plan, in Markdown: the comment the GitHub Action keeps on each pull request |
| `bitabu rules [--strict]` | The team's rules in `.bitabu-rules/`: Cypher queries that should return nothing, run read-only |
| `bitabu verify [task]` | The task's verification command, stale docs and task lines for the changed files, the log |
| `bitabu hooks install [--agent claude-code\|gemini\|codex]`, `bitabu hook <event>` | The hooks for Claude Code, Gemini CLI or Codex |
| `bitabu graph --html [file]` | The project as a 3D, 2.5D or 2D view in one offline HTML file (read-only) |
| `bitabu graph --serve [port]` | The same view live on localhost, refreshed every 5 s |
| `bitabu measure` | Estimate (characters ÷ 4): what an agent could read about a file, against `context_for` |
| `bitabu query "<cypher>"`, `bitabu stats` | Read-only Cypher on the graph; nodes by label |
| `bitabu mcp` | The MCP server for any agent |

`bi` is a short alias for `bitabu`.

| MCP tool | For the agent |
|---|---|
| `since_last_sync` | What changed since the last chat on this machine; with a session id, that chat's start summary plus what arrived since |
| `context_for` | Before editing a file: what applies to it, and who knows it |
| `stale_tasks`, `stale_docs` | What stopped being true, with its commit; `stale_tasks` can re-run their checks |
| `what_if` | Before committing: the tasks and docs this change would leave stale |
| `spec_item`, `propose_spec_change` | Read a requirement or task; propose new wording (a person applies it) |
| `propose_decision`, `propose_pitfall` | Record a decision or pitfall (a person confirms it) |
| `search_log` | Before deciding: what the log already says, found by its words |
| `inbox` | The unread messages from chats on other machines |
| `claim`, `release`, `claims` | Take a spec task (with its brief) or files; see who holds what |
| `free_tasks` | Before taking a task: the open tasks, with what each would run into right now |
| `verify` | Check the work before saying it is done |

For Claude Code: `claude mcp add bitabu -- bitabu mcp`. If `bitabu` lives in a virtual environment, active or not when
you run it, `bitabu hooks install` writes the hooks with its full path and prints this line with it too: a chat started
later does not have your shell's virtual environment.

Gemini CLI and Codex get the same hooks, in their own settings and words, so chats of different agents share one board:

```sh
bitabu hooks install --agent gemini   # .gemini/settings.json; then: gemini mcp add bitabu bitabu mcp
bitabu hooks install --agent codex    # .codex/hooks.json; then, once per machine: codex mcp add bitabu -- bitabu mcp
```

Both run project hooks only once you trust the folder and the hooks. Codex names the files it edits inside its patch;
BitaBu reads them from there, so one patch over several files is checked file by file. Other agents take the MCP
command in their own settings.

Tried on Linux on 2026-12-09 with Claude Code, Gemini CLI 0.73.0 and Codex 0.175.0 in the demo: each agent's start message showed the
chat of another agent and its task, and an edit by Gemini or Codex of a file the Claude Code chat held was stopped with
the reason, then went through in Codex once the person agreed.

## Install

Requirements: Python 3.10+, git, and the `relate` CLI.

```sh
# Relate (macOS/Linux)
curl -sSfL https://relatedb.ai/install.sh | bash
relate extension install git-to-graph
# Relate (Windows PowerShell)
irm https://relatedb.ai/install.ps1 | iex

relate telemetry off
pip install -e .          # from this repository: the `bitabu` command and its alias `bi`
```

**For Claude Code, as a plugin.** No `pip install`, no hooks install, no `claude mcp add`: the plugin brings the hooks,
the MCP tools, the `bitabu` command for Claude's shell and the skills `/bitabu:take`, `/bitabu:board`,
`/bitabu:verify` and `/bitabu:stale`, and runs this repository with the first Python 3.10+ it finds (BitaBu uses
only Python's standard library). Relate is still installed as above.

```sh
claude plugin marketplace add joseahernandez0725/bitabu
claude plugin install bitabu@bitabu               # every project; add --scope project to share it in one repository
```

Without the `claude` command on your PATH (the desktop app alone), the same two lines work inside Claude Code as
`/plugin marketplace add joseahernandez0725/bitabu` and `/plugin install bitabu@bitabu`. To update it later,
`claude plugin marketplace update bitabu` and then `claude plugin update bitabu@bitabu`; a copy installed before
version 0.2.0 needs `claude plugin uninstall bitabu@bitabu` and the install line again.

Installed for every project, it acts only in repositories that use BitaBu (a `.worklog/` or a `.bitabu/`; `bitabu
build` makes one), and stays quiet where `bitabu hooks install` already put its hooks, so nothing runs twice. Tried on
Linux and Windows on 2026-12-09 in real Claude Code chats: start message, MCP tools, skills and the shell command,
with nothing installed by hand. Its MCP server starts through git, which BitaBu needs anyway and which runs it with its own `sh`: Windows starts
MCP servers outside Git Bash, where `sh` is not on the PATH. If the tools do not load, the `bitabu` command in Claude's
shell does the same.

## Platforms

- **Linux and macOS:** `bitabu build` uses Relate's official `git-to-graph` extension. CI runs on every push on Linux
  (Python 3.10 and 3.12) and macOS (Python 3.12), including `bitabu demo`.
- **Windows:** Relate's extension channel serves macOS and Linux only, so BitaBu includes an importer that writes the
  same schema; it is the path used during development. CI runs the tests and the demo on Windows on every push.
- **Same repository, same graph:** on every push, CI builds the demo with both importers and compares the nodes by
  label and the relationships by type, and a test checks that `bitabu stale` in the demo prints exactly what "Try it"
  shows, on all three systems.

## Built with

- **Relate:** the embedded graph database as a directory store (chats read it with `--read-only` while one process
  writes), Cypher, its MCP server, and the official `git-to-graph` extension on Linux and macOS. On
  Windows, where the extension is not available, BitaBu's own importer writes the same schema.
- **Agents it works with:** Claude Code (hooks and MCP tools, or the plugin), Gemini CLI and Codex (hooks and MCP
  tools).
- **Third-party:** three.js, three-spritetext and 3d-force-graph (MIT), bundled for the offline view; Relate's
  WebAssembly build (`@relate/relate-wasm`, Apache-2.0), fetched with its checksum by the Pages workflow for the Cypher
  page.
- **AI tools:** Claude Code as a pair programmer; Gemini CLI and Codex to test the hooks. BitaBu itself calls no AI
  model.

## Built during the hackathon

Everything in this repository, except the libraries bundled in `src/bitabu/vendor/`, was written during the submission
period, starting on 2026-11-30. The history shows it:
every stage has its own document in `docs/stages/` and its log entries in `.worklog/`.

Prior work that is **not** part of this project:
- **ContentBu**, the author's earlier project, was used only as a sample repository for the measurements, cloned
  read-only at commit `a1ed652`. No code or file from it is included here.

## AI use

BitaBu was built with Claude Code as a pair programmer; commits are co-authored. Gemini CLI and Codex were used to test
the hooks with those agents. The design decisions, the measurements and the review of every stage were done by the
author. BitaBu itself does not call any AI model: it is a plain Python tool that AI agents use through its CLI, hooks
and MCP server.

## Limits

- The board of chats is per machine; chats on other machines learn through git and the log, not in real time.
- Automatic warnings need an agent with hooks (Claude Code, Gemini CLI or Codex); other agents get the MCP tools only.
- Shell commands are watched in Claude Code only. The stop before one is a guess from its text: a script that writes a
  file its command does not name is noticed after it ran. What a command left running in the background writes later, and
  files git ignores, are not seen; a command that changes more than 200 files takes none.
- Codex: run without a person (`codex exec`), it cancels every MCP call that needs an approval, so approve BitaBu's
  tools in Codex's settings for unattended runs. And since Codex keeps its chats in a background server, a chat leaves
  the board about a minute after you quit it.
- Windows: no official `git-to-graph`, so BitaBu's importer builds the same graph; the plugin's hooks run in Git Bash,
  which Claude Code uses on Windows.
- The official `git-to-graph` 0.14 needs glibc 2.39 (Ubuntu 24.04 or newer). On an older Linux, such as Debian 12,
  `bitabu build` says so and builds the same graph with BitaBu's importer.
- The pull request comment needs GitHub Actions. On a pull request from a fork it goes to the job summary only, since
  the token there cannot comment.
- A message from another machine reaches a chat when it starts or edits, at most every 5 minutes, not in real time;
  before an edit only Claude Code shows it to the agent (in the others, to the person).
- `bitabu clashes` compares lines, not meaning, and sees branches as last fetched.
- Comments are recognised by the file's extension with a small scanner, not a parser; when it is unsure, the change counts.
- The warning about notes that contradict a decision compares words, not meaning: it misses a note written in other words.

## What we got wrong

- **The first token measurement was invalid.** Both copies of the sample repository sat inside this project's folder,
  whose `.mcp.json` also gave the "without BitaBu" chat the BitaBu tools. The round was discarded and repeated with
  copies outside any configured folder.
- **"Nobody reviewed the task" was too coarse.** Any edit of a spec's `tasks.md` counted as reviewing every task in it,
  so BitaBu missed tasks that a chat without BitaBu found. Measuring showed it; now a task is reviewed only when a
  commit changes its own lines.
- **A warning nobody saw.** The first version of the edit hook answered "ask"; in Claude Code's auto permission mode
  that is resolved silently. It now stops the edit once and tells the agent why.
- **An estimate that flattered us.** Before measuring, an estimate (characters ÷ 4) said "42× fewer tokens"; real chats
  on 2026-12-01 gave −6% and −35% of the final context. The README reports only the measured numbers.
- **A brief that was too narrow.** In the first two-chat test of task briefs, one chat did not tick its own task: it took
  `tasks.md` for a file outside its routes. The `tasks.md` of a task's own spec is now part of the task, and the brief
  says so.

## Tests

```sh
python -m unittest discover -s tests
```

More than 200 tests; they build small invented repositories on the fly, and one of them runs the Cypher queries shown
above from this README. No real project data is used.

## The name

_Bitácora_ is Spanish for a ship's log, from the same root as English _binnacle_, the stand that holds the compass:
the plan ahead and the record behind, kept together.

## License

Apache-2.0. The 3D view bundles three.js, three-spritetext and 3d-force-graph, all MIT; their licenses are in [`src/bitabu/vendor/`](src/bitabu/vendor/).
