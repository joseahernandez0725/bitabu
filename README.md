# BitaBu — plan, record, coordinate

[![CI](https://github.com/joseahernandez0725/organized-work/actions/workflows/ci.yml/badge.svg)](https://github.com/joseahernandez0725/organized-work/actions/workflows/ci.yml)
[![License: Apache-2.0](https://img.shields.io/badge/license-Apache--2.0-blue.svg)](LICENSE)

_Bitácora_ is Spanish for a ship's log, from the same root as English _binnacle_, the stand that holds the compass.
BitaBu is organized work for AI agents: specs are written once and start lying. This one stays true with every commit, keeps a log of every stage so nothing is
forgotten, and lets multiple chats or machines work in parallel without stepping on each other.

Built on [Relate](https://relatedb.ai/), the embedded graph database by Neo4j.

## Try it in 2 minutes

Needs Python 3.10+, git and the `relate` CLI ([install](#install)). `bitabu demo` creates a small invented repository
(one made-up bakery, fixed dates, no network) and builds its graph:

```sh
pip install -e .            # from this repository
bitabu demo                 # creates ./bitabu-demo
cd bitabu-demo
bitabu stale                # task 2 is stale: its code changed, its spec lines did not
bitabu stale --docs         # docs/payments.md is stale
bitabu context src/payments.py
bitabu claim "Receipts" src/receipts.py    # then, in a second terminal: bitabu claims
bitabu stage close          # drafts the stage document from the log and git
```

What `bitabu stale` answers there (the commit ids are the same on every machine):

```text
1 done task whose code changed after it was ticked. Paths are relative to the repository root.

Commits that left the most tasks unreviewed:
- 4575df5 2026-11-06 "payments: optional tip added to the charge": 1 task

Tasks:

- checkout/2 — Card payments in `src/payments.py`
  done in 7859db0 (2026-11-04); covers checkout/2.1, checkout/2.2
  src/payments.py: changed in 4575df5 2026-11-06 "payments: optional tip added to the charge"
```

Task 4 changed too, but the same commit revised the task's own lines in the spec, so it is not reported.

## Why a graph (and why Relate)

BitaBu's questions are a few hops long and often ask for something that is *not* there (no later review, no newer
doc). Here are three, as the Cypher BitaBu runs, on the demo above. Run them inside `bitabu-demo`; the output is what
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

**What Relate provides and what BitaBu adds.** Relate is the embedded graph database (one process, Cypher, an MCP
server that BitaBu talks to), and its official `git-to-graph` extension writes the git half: `Commit`, `File`,
`Person`, `TOUCHED`, `AUTHORED`, `CO_CHANGED`. BitaBu adds the other half — `Spec`, `Requirement`, `Task`, `Doc`,
`MENTIONS`, `COMPLETED_IN`, `IMPLEMENTED_IN`, `REVISITED`, the log's `Decision`, `Pitfall`, `Stage`, `Handover` and
`Change` with `AFFECTS` and `SUPERSEDES`, and `RENAMED_TO` — joined to Relate's half by the file path. The same
questions could be written in SQL, but as recursive joins and anti-joins; here each is one pattern.

**What goes in git and what does not.** The graph is derived: every machine rebuilds it from the repository, and it is
never committed. The log is not derivable (why a decision was taken), so it lives in git as one Markdown file per entry,
which merges cleanly; Relate's own Markdown mode was tried first and conflicted in git on its per-label `index.md`,
`log.md` and `manifest.json`. The graph is a Relate directory store, so hooks and chats can read it with
`--read-only=live` while one process writes; a single `.rl` file refuses every other process while a writer holds it.
The board of chats and claims is the one piece outside the graph: many short-lived hooks write it at once, and a Relate
store admits one writer, so it is a small file in the git common directory.

## What it does today

`bitabu build` reads a repository and builds one graph:

- **git history**: `:File`, `:Commit`, `:Person`, `TOUCHED`, `CO_CHANGED`, `AUTHORED`, the same schema as Relate's
  `git-to-graph`. On macOS/Linux it uses the official extension; on Windows, where Relate's extensions are not
  available, a built-in importer writes the same graph. **Same repo, same graph, on Linux and Windows.**
- **specs** in the requirements → design → tasks shape: `:Spec`, `:Requirement` (with acceptance criteria), `:Task`,
  and which requirements each task covers.
- **docs**: every Markdown file, which files it mentions, and the last commit that changed it.
- **links**: the commit that ticked each task's box, and the files that implement it.

The Markdown files stay the source of truth. The graph is derived, rebuilt on each machine, and never committed.

## Changing what a spec says

When the code moved on, the spec can follow — but never on its own. The agent proposes new wording for one
requirement or task (MCP: `spec_item`, then `propose_spec_change`), with the reason and the commit that made the old
text untrue. You decide:

```sh
bitabu spec pending           # each proposal: target, evidence commit, why, - old / + new
bitabu spec apply <id>        # edits the .md (only if the old text is still there exactly) and confirms
bitabu spec reject <id>       # turns it down; the spec is not touched
```

Applying changes only that wording, keeps the file's line endings, and leaves a `change` entry in the log, so the
commit carries both the new spec text and why it changed.

## The log

What cannot be derived from the code (decisions and why, pitfalls, hand-overs, stages) lives in `.worklog/`, one
Markdown file per entry. `bitabu build` loads it into the graph, so `context_for` puts the pitfalls and decisions of a
file in front of the agent before it edits.

```sh
bitabu log check              # ids, paths (following git renames), links, states; exit 1 on errors
bitabu log check --verbose    # also each note: renamed paths it followed, snapshots citing superseded entries
bitabu log list --stage STAGE_02 --type pitfall
bitabu log propose decision "One open period per client" --why "Two confuse the client" --affects src/job.py
bitabu log pending            # what is waiting for your approval
bitabu log confirm <id>       # approve (the full id or its unique topic)
```

**The agent proposes, the code verifies, the person approves.** Agents record decisions and pitfalls with the MCP
tools `propose_decision` and `propose_pitfall`; the code fills in the id, date, machine, open stage and folder, and
refuses a path that does not exist or a link to an entry that is not in force. Every entry is born `proposed`, and
there is no confirm tool over MCP: only a person confirms. Entries are never edited; a change of mind is a new entry
with `supersedes`.

`bitacora` is an alias of `log`: Spanish for a ship's log, where the name BitaBu comes from.

## Parallel chats

Several chats (or agents) can work in the same repository on one machine, each ideally in its own git worktree.
BitaBu keeps a board of who is working and which files each one holds, shared by all the worktrees of the repository
and never committed (`<git-common-dir>/bitabu/sessions.json`).

```sh
bitabu hooks install          # Claude Code: session start, before/after editing a file, session end
bitabu claims                 # active chats and what each one holds
bitabu claim "Tuesday reminder" src/job.py   # take files for a task (agents: MCP tool `claim`)
```

- When a chat starts, it is told its session id and who else is working.
- Editing a file makes the chat hold it. If another chat edits a file someone holds, **you are asked first**: a warning,
  not a lock.
- Closing a chat, or 30 minutes of silence, releases its files.

Until the package is installed, hooks can call `python scripts/bitabu_dev.py` (`bitabu hooks install --command
"python /path/to/scripts/bitabu_dev.py"`).

## Stages

A stage is a stretch of work with a goal. While it is open, every new entry is tagged with it; when it closes, BitaBu
drafts the stage document from the log and git, and you finish it.

```sh
bitabu stage open STAGE_04A "Hooks for Claude Code"
bitabu stage status           # entries, commits and files so far; ready to close?
bitabu stage close            # 1st run: drafts docs/stages/STAGE_04A-….md from the log and git
                              # you review it and add what only you know
bitabu stage close            # 2nd run: checks the document (ids, paths) and closes the stage
```

A stage with proposed entries does not close, and the document of a closed stage is never edited: if a decision changes
later, `bitabu log check` warns that the document cites a superseded entry.

## The project's own log

This repository uses its own format from day one: [`.worklog/`](.worklog/README.md) holds decisions, pitfalls,
hand-overs and stages (one file per entry, never edited, born `proposed`), and [`docs/stages/`](docs/stages/) holds the
snapshot written when each stage closed.

## Install

Requirements: Python 3.10+, git, and the `relate` CLI.

```sh
# Relate (macOS/Linux)
curl -sSfL https://relatedb.ai/install.sh | bash
# Relate (Windows PowerShell)
irm https://relatedb.ai/install.ps1 | iex

relate telemetry off
pip install -e .        # installs the `bitabu` command and its short alias `bi`
```

## Use

```sh
bitabu build                      # graph in .bitabu/graph (git-ignored)
bitabu stale                      # done tasks whose code changed after they were ticked, with the commit that did it
bitabu stale --docs               # docs that mention code changed after the doc was last edited
bitabu context src/app/job.py     # what to know before touching a file
bitabu sync                       # what changed since the last chat on this machine (since_last_sync)
bitabu measure                    # dated token measurement: today's reading vs context_for, per file
bitabu stats                      # nodes by label
bitabu query "MATCH (t:Task)-[:COMPLETED_IN]->(c:Commit) RETURN t.key, c.subject LIMIT 5"
```

Every warning comes with evidence: *"stopped being true in this commit"*, never *"the model thinks…"*. Whether the
text is really wrong is for the agent to read and for you to approve.

**Measured with real agents.** The same question ("what applies to this file before I change it, and what stopped
being true?") was asked in two fresh Claude Code chats on two identical copies of the sample repository, one with
BitaBu and one without, and read from the app's usage meter (2026-12-01). Sample repo: ContentBu at commit `a1ed652`,
the author's earlier project, which is private; the mechanics are reproducible with `bitabu demo`, the token numbers
are not.

| Question | Without BitaBu | With BitaBu |
|---|---:|---:|
| "What applies to this file before I change it?" — whole context | 97,009 tokens, 12 turns | 91,107 (−6%), 8 turns |
| "Which done tasks have code that changed after?" — whole context | 127,643 tokens, 19 turns | 82,586 (−35%), 3 turns |

On the first question both answers were equally good; BitaBu went there directly. On the second, the first run showed
that BitaBu's rule for "nobody reviewed the task" was too coarse (it missed tasks the other chat found); after the fix
— a task counts as reviewed only when a commit changed its own lines — BitaBu found all of them but one, in 3 turns
instead of 19. Most of the context is fixed (system prompt, tools) and the agent
still reads the code to verify, so the saving depends on the question. `bitabu measure` gives a per-file upper bound (everything
an agent could read about a file against `context_for`: about 83,000 vs 2,000 tokens on the five most changed files,
characters ÷ 4; see [`docs/measurements/`](docs/measurements/)). When a chat starts, the session-start hook adds a
short `since_last_sync` summary.

## Any agent

`bitabu mcp` serves `since_last_sync`, `context_for`, `stale_tasks`, `stale_docs`, `spec_item`,
`propose_spec_change`, `propose_decision`, `propose_pitfall`, `claim`, `release` and `claims` over MCP stdio, so
Claude Code, Codex, Gemini CLI, Cursor or Kiro can use the same graph. For Claude Code, in the repository:

```sh
claude mcp add bitabu -- bitabu mcp
```

Other agents take the same command (`bitabu mcp`) in their MCP settings. `bi` is a short alias for `bitabu`.

## Tests

```sh
python -m unittest discover -s tests
```

The tests build a tiny invented repository on the fly; no real project data is used.

## License

Apache-2.0
