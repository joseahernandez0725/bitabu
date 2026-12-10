# STAGE_14 — README for the submission: what BitaBu is, for whom, and what it measured

Closed 2026-12-09 · machine `jose`.
This document is a snapshot and is not edited after closing. What is true today lives in `.worklog/`.

## What was done

Goal when it opened: README for the submission: what BitaBu is, for whom, and what it measured, with limits and what it is built with

The README for the submission, from a review of commit 1f80ea0 written as numbered changes. It opens with what BitaBu is, for whom and which problem it solves, and five points each backed by something a judge can check; Try it installs Relate, clones and makes a virtual environment, with the PATH line a fresh machine needs right after Relate's installer; Why a graph comes before Results, which keeps only measured numbers (the 42x estimate stays as a lesson, and its document is titled an estimate); The three pillars becomes How it works, with a new part for several people on their own computers; new sections Built with and Limits; the dates of the three-agent and plugin tests; and the view is described as built from the graph, the log and git, since stages and teams as graph relationships are not in this submission. The same sentence goes to pyproject, the plugin and the marketplace. 114 tests pass, the opening's links reach their sections, and Try it run from a fresh clone of GitHub in a clean shell printed exactly the stale output the README shows.

## Decisions

- `2026-12-09-jose-readme-submission` — The README for the submission opens with what BitaBu is (the project's logbook, checked against the code, for chats, people and agents working in parallel), for whom and which problem it solves, and five points each backed by the code, a dated measurement, the three-agent test or the graph; it says only what the tagged code does. The 42x estimate leaves Results and stays only as a lesson; Why a graph comes before Results; new sections for several people, Built with and Limits. The view is described as built from the graph, the log and git, since improvement 1 (stages and teams as graph relationships) is not in the submission.

## Carried to the next stage

Outside the repository: the repository's description on GitHub, the video and its link in the opening (the [link] placeholder), the Devpost page and the submission tag. Recount the tests on the day of the submission.

## Files (5)

- `.claude-plugin/marketplace.json`
- `.claude-plugin/plugin.json`
- `README.md`
- `docs/measurements/2026-12-01-contentbu.md`
- `pyproject.toml`

## Commits

- `582eec6` Open stage 14: the README for the submission, with what BitaBu is and for whom, the measured results only, several people, Built with and Limits
- plus 2 uncommitted changes, to commit together with the closing entry
