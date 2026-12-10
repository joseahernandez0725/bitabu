# .worklog — the project's log

What cannot be derived from the code lives here: decisions and why, pitfalls, hand-overs and stages.
Everything that can be derived (files, commits, specs, mentions) is rebuilt by `bitabu build` and is not stored here.

## Rules

- **One file per entry**, named `<date>-<machine>-<topic>.md`. Two machines never edit the same file, so git never
  conflicts.
- **Entries are not edited.** A change is a new entry with `supersedes: <id>` (like ADRs).
- **Every entry is born `proposed`** and counts only when a person sets it to `confirmed`.
  The agent proposes, the code verifies, the person approves.
- **Line endings are LF** on every machine (see `.gitattributes`).

## Folders

| Folder | `type` | What for |
|---|---|---|
| `stages/` | `stage` | Open or close a stage of the project |
| `decisions/` | `decision` | Something decided, with its reason |
| `pitfalls/` | `pitfall` | Something non-obvious to remember when touching certain files |
| `handovers/` | `handover` | What a chat leaves done and pending when it closes |

## Front matter

```yaml
---
type: decision            # stage | decision | pitfall | handover
id: 2026-11-30-desktop-4uf2dqm-builtin-git-importer   # = file name without .md
status: confirmed         # proposed | confirmed  (stage: open | closed)
stage: STAGE_01           # the stage it belongs to
affects:                  # repo paths, "/"-separated, checked to exist
  - src/bitabu/gitimport.py
supersedes:               # id of the entry this one replaces, if any
---
One or two lines: what was decided.

Why: the reason.
```

## Stage numbers

`STAGE_<NN>[<letter>]`: the number is the step of the build plan (a milestone); a letter marks a sub-stage, one
piece of that step that closes on its own with its own short document (`STAGE_03A`, `STAGE_03B`…). A small step has
no letter. Closed stages are never renamed.

There is no STAGE_06: step 6 of the build plan, the graph view, was built inside stage 05 (STAGE_05G to STAGE_05I).

Stage documents (the snapshot written when a stage closes) live in `docs/stages/` and are never edited afterwards.
