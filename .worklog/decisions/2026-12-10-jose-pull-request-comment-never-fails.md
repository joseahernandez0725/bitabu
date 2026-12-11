---
type: decision
id: 2026-12-10-jose-pull-request-comment-never-fails
status: confirmed
stage: STAGE_31
affects:
  - .github/workflows/pr.yml
  - src/bitabu/review.py
supersedes: 
---
The pull request comment never fails the check, and on a pull request from a fork it goes to the job summary only; never pull_request_target.
Why: pull_request_target runs the pull request's code with a token that can write; a warning that cannot block keeps the person deciding
