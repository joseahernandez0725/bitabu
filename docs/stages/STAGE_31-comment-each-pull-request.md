# STAGE_31 — a comment on each pull request: what the change means for the plan

Closed 2026-12-10 · machine `jose`.
This document is a snapshot and is not edited after closing. What is true today lives in `.worklog/`.

## What was done

Goal when it opened: a comment on each pull request: what the change means for the plan, from the graph of the pull request

People on other computers coordinate in the pull request, and BitaBu reached them only when they opened a chat. `bitabu pr --base <ref>` (new module `review.py`) asks the graph the usual questions, kept to the pull request's own commits (`git rev-list --no-merges base..head`) and files (`git diff --name-only base...head`): the done tasks and docs the change leaves behind, the pitfalls and decisions on its files, the files that usually change with them but are not in it, who knows its code files (without the pull request's author) and the tasks it ticks. The answer is Markdown whose first line, `<!-- bitabu -->`, lets the new workflow `.github/workflows/pr.yml` find its own comment and keep one per pull request up to date. The workflow uses `pull_request`, never `pull_request_target`, never fails the check, and on a pull request from a fork writes to the job summary only. Tried on BitaBu itself since `3981d15`: 46 pitfalls and decisions on the changed files and 8 files that usually change with them. 155 tests pass.

## Decisions

- `2026-12-10-jose-pull-request-comment-never-fails` — The pull request comment never fails the check, and on a pull request from a fork it goes to the job summary only; never pull_request_target.

## Carried to the next stage

The workflow has not run on a real pull request yet: a draft pull request would show its first comment, and a second push should update that same comment. Next: re-running the checks of stale tasks (improvement 13).

## Commits

- none since the stage opened
- plus 8 uncommitted changes, to commit together with the closing entry
