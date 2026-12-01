---
type: pitfall
id: 2026-12-01-desktop-4uf2dqm-no-setuptools-dev-launcher
status: confirmed
stage: STAGE_04A
affects:
  - scripts/bitabu_dev.py
  - pyproject.toml
supersedes: 
---
Python 3.14 ships without setuptools, so pip install -e . fails offline; until it is installed, hooks call python scripts/bitabu_dev.py, which runs BitaBu from the checkout.
