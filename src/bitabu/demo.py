"""`bitabu demo`: a small invented repository that shows the three pillars in two minutes.

Everything is made up (one invented bakery, invented people), local, with fixed dates,
so the result is the same on every machine:

- task 2 (card payments) is stale: its code changed later and nobody touched its lines;
- docs/payments.md and the checkout design spec are stale: they describe files that changed after them;
- task 4 (refunds) changed too, but that commit also revised the task's own lines
  (REVISITED), so it is not stale;
- the log has two confirmed decisions, one confirmed pitfall, a closed stage and an open one.
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

MARKER = ".bitabu-demo"
AUTHOR = ("Demo Author", "demo@example.invalid")
MACHINE = "demo-laptop"

REQUIREMENTS = """\
# Requirements Document

## Introduction

Checkout for Harbor Lane Bakery, an invented bakery: cart, card payments, receipts, refunds and a daily report.

## Requirements

### Requirement 1: Cart

#### Acceptance Criteria

1. THE cart SHALL keep every amount in integer cents.
2. THE cart SHALL add tax after the subtotal, never per item.

### Requirement 2: Card payments

#### Acceptance Criteria

1. THE payment SHALL charge the cart total once.
2. THE payment SHALL never store the card number.

### Requirement 3: Receipts

#### Acceptance Criteria

1. THE receipt SHALL list every item and the total.

### Requirement 4: Refunds

#### Acceptance Criteria

1. THE refund SHALL go back to the original payment, never to cash.

### Requirement 5: Daily report

#### Acceptance Criteria

1. THE report SHALL sum the day's payments minus refunds.
"""

DESIGN = """\
# Design

- `src/cart.py` keeps amounts in cents and adds tax at the end.
- `src/payments.py` charges the total once and keeps only the last four digits.
- `src/receipts.py` renders the receipt.
- `src/refunds.py` sends money back to the original payment.
- `src/report.py` sums the day.
"""

TASKS = """\
# Implementation Plan

- [{t1}] 1. Cart totals in `src/cart.py`
  - _Requirements: 1.1, 1.2_
- [{t2}] 2. Card payments in `src/payments.py`
  - Charge the total once; keep only the last four digits.
  - _Requirements: 2.1, 2.2_
- [ ] 3. Receipts in `src/receipts.py`
  - _Requirements: 3.1_
- [{t4}] 4. Refunds in `src/refunds.py`
  - Back to the original payment.{t4note}
  - _Requirements: 4.1_
- [ ] 5. Daily report in `src/report.py`
  - _Requirements: 5.1_
"""

PAYMENTS_DOC = """\
# Payments

`src/payments.py` charges the cart total once with `charge(total_cents, card)`.
It keeps only the last four digits of the card.
"""

CODE = {
    "src/cart.py": "def total(items, tax_rate):\n    subtotal = sum(cents for _, cents in items)\n    return subtotal + round(subtotal * tax_rate)\n",
    "src/payments.py": "def charge(total_cents, card):\n    return {'amount': total_cents, 'card': card[-4:]}\n",
    "src/receipts.py": "def render(items, total_cents):\n    raise NotImplementedError\n",
    "src/refunds.py": "def refund(payment, cents):\n    return {'to': payment['card'], 'amount': -cents}\n",
    "src/report.py": "def daily(payments, refunds):\n    raise NotImplementedError\n",
}


def entry(type_: str, folder: str, topic: str, status: str, stage: str, affects: list[str], body: str,
          date: str, supersedes: str = "") -> tuple[str, str]:
    entry_id = f"{date}-{MACHINE}-{topic}"
    lines = ["---", f"type: {type_}", f"id: {entry_id}", f"status: {status}", f"stage: {stage}", "affects:"]
    lines += [f"  - {a}" for a in affects]
    lines += [f"supersedes: {supersedes}", "---", body, ""]
    return f".worklog/{folder}/{entry_id}.md", "\n".join(lines)


STAGE_01_DOC = """\
# STAGE_01 — Cart and payments

Closed 2026-11-04 · machine `demo-laptop`.

## What was done

Cart totals and card payments, with amounts in cents.

## Decisions

- `2026-11-02-demo-laptop-amounts-in-cents` — Amounts are stored in integer cents.
"""


class DemoError(RuntimeError):
    pass


def _git(repo: Path, *args: str, date: str | None = None) -> str:
    env = {**os.environ}
    if date:
        env["GIT_AUTHOR_DATE"] = env["GIT_COMMITTER_DATE"] = date
    run = subprocess.run(["git", "-c", f"user.name={AUTHOR[0]}", "-c", f"user.email={AUTHOR[1]}",
                          "-c", "core.autocrlf=false", "-c", "commit.gpgsign=false", "-C", str(repo), *args],
                         capture_output=True, text=True, encoding="utf-8", env=env)
    if run.returncode != 0:
        raise DemoError(f"git {' '.join(args)}: {run.stderr.strip()}")
    return run.stdout


def _remove_tree(path: Path) -> None:
    """rmtree that also removes read-only files (git's objects are read-only on Windows)."""
    import stat

    def clear_and_retry(func, target, _exc):
        os.chmod(target, stat.S_IWRITE)
        func(target)

    if sys.version_info >= (3, 12):
        shutil.rmtree(path, onexc=clear_and_retry)
    else:
        shutil.rmtree(path, onerror=clear_and_retry)


def _write(repo: Path, rel: str, text: str) -> None:
    path = repo / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)


def _commit(repo: Path, message: str, day: int) -> None:
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", message, date=f"2026-11-{day:02d}T10:00:00+00:00")


def create(target: Path, force: bool = False) -> Path:
    target = target.resolve()
    if target.exists():
        if not force:
            raise DemoError(f"{target} already exists; use --force to recreate the demo there")
        if not (target / MARKER).exists():
            raise DemoError(f"{target} exists and is not a BitaBu demo; refusing to delete it")
        _remove_tree(target)
    target.mkdir(parents=True)
    _write(target, MARKER, "Created by `bitabu demo`. Invented data; safe to delete.\n")
    _write(target, ".gitignore", ".bitabu/\n" + MARKER + "\n")
    _write(target, "README.md", "# Harbor Lane Bakery checkout (BitaBu demo)\n\nInvented sample repository created by "
                                "`bitabu demo`.\n")
    _git(target, "init", "-q", "-b", "main")

    spec = "specs/checkout"
    tasks = lambda **kw: TASKS.format(**{"t1": " ", "t2": " ", "t4": " ", "t4note": "", **kw})  # noqa: E731

    # 1. spec and skeleton, stage 01 opened
    _write(target, f"{spec}/requirements.md", REQUIREMENTS)
    _write(target, f"{spec}/design.md", DESIGN)
    _write(target, f"{spec}/tasks.md", tasks())
    for rel, text in CODE.items():
        _write(target, rel, text)
    _write(target, *entry("stage", "stages", "stage-01-cart-payments", "open", "STAGE_01", [],
                          "STAGE_01 opened on 2026-11-02: Cart and payments", "2026-11-02"))
    _write(target, *entry("decision", "decisions", "amounts-in-cents", "confirmed", "STAGE_01", ["src/cart.py"],
                          "Amounts are stored in integer cents.\nWhy: floats lose cents when adding tax.",
                          "2026-11-02"))
    _write(target, *entry("pitfall", "pitfalls", "never-round-before-tax", "confirmed", "STAGE_01",
                          ["src/cart.py", "src/payments.py"],
                          "Never round before tax: add tax to the subtotal, then round once.", "2026-11-02"))
    _commit(target, "checkout spec and skeleton", 2)

    # 2. task 1 done
    _write(target, "src/cart.py", CODE["src/cart.py"].replace("round(", "int(round(") .replace("tax_rate)\n",
                                                                                             "tax_rate))\n"))
    _write(target, f"{spec}/tasks.md", tasks(t1="x"))
    _commit(target, "task 1: cart totals in cents", 3)

    # 3. task 2 done, with its doc; stage 01 closed, stage 02 opened
    _write(target, "src/payments.py", CODE["src/payments.py"] + "\n\ndef last4(card):\n    return card[-4:]\n")
    _write(target, "docs/payments.md", PAYMENTS_DOC)
    _write(target, f"{spec}/tasks.md", tasks(t1="x", t2="x"))
    _write(target, "docs/stages/STAGE_01-cart-payments.md", STAGE_01_DOC)
    _write(target, *entry("stage", "stages", "stage-01-closed", "closed", "STAGE_01",
                          ["docs/stages/STAGE_01-cart-payments.md"],
                          "STAGE_01 closed on 2026-11-04.\nSnapshot: docs/stages/STAGE_01-cart-payments.md",
                          "2026-11-04", supersedes=f"2026-11-02-{MACHINE}-stage-01-cart-payments"))
    _write(target, *entry("stage", "stages", "stage-02-refunds-receipts", "open", "STAGE_02", [],
                          "STAGE_02 opened on 2026-11-04: Refunds and receipts", "2026-11-04"))
    _commit(target, "task 2: card payments; close stage 01, open stage 02", 4)

    # 4. task 4 done, with a decision
    _write(target, "src/refunds.py", CODE["src/refunds.py"].replace("payment['card']", "payment['id']"))
    _write(target, f"{spec}/tasks.md", tasks(t1="x", t2="x", t4="x"))
    _write(target, *entry("decision", "decisions", "refunds-original-payment", "confirmed", "STAGE_02",
                          ["src/refunds.py"],
                          "Refunds go back to the original payment, never to cash.\nWhy: the bank reconciles by "
                          "payment id.", "2026-11-05"))
    _commit(target, "task 4: refunds to the original payment", 5)

    # 5. payments change (tips) without touching task 2's lines or the doc: task 2 and the doc go stale
    _write(target, "src/payments.py", CODE["src/payments.py"].replace(
        "def charge(total_cents, card):\n    return {'amount': total_cents",
        "def charge(total_cents, card, tip_cents=0):\n    return {'amount': total_cents + tip_cents")
        + "\n\ndef last4(card):\n    return card[-4:]\n")
    _commit(target, "payments: optional tip added to the charge", 6)

    # 6. refunds change, and the task's own lines are revised in the same commit (REVISITED)
    _write(target, "src/refunds.py", CODE["src/refunds.py"].replace("payment['card']", "payment['id']")
           .replace("def refund(payment, cents):", "def refund(payment, cents, reason=''):"))
    _write(target, f"{spec}/tasks.md", tasks(t1="x", t2="x", t4="x",
                                             t4note=" A refund carries a reason (added 7 Nov)."))
    _commit(target, "refunds carry a reason; task 4 updated", 7)

    # 7. receipts and the daily report change together a second time (the skeleton was the first): the brief of
    # either open task foresees the other file. Last in the history, so no commit id above changes.
    currency = "CURRENCY = 'USD'  # receipts and the daily report show the same currency\n\n\n"
    _write(target, "src/receipts.py", currency + CODE["src/receipts.py"])
    _write(target, "src/report.py", currency + CODE["src/report.py"])
    _commit(target, "receipts and report: one currency for both", 8)
    return target


def instructions(target: Path) -> str:
    # compare resolved paths: on Windows the working folder may be in short form (C:\Users\JOSALE~1)
    try:
        shown = str(target.resolve().relative_to(Path.cwd().resolve()))
    except ValueError:
        shown = str(target.resolve())
    return "\n".join([
        f"Demo ready in {shown}", "Try:",
        f"  cd {shown}",
        "  bitabu stale                      # task 2 is stale: its code changed, its spec lines did not",
        "  bitabu stale --docs               # docs/payments.md and the design spec are stale",
        "  bitabu context src/payments.py    # the pitfall, the task, the stale doc, before you edit",
        "  bitabu claim \"Receipts\" src/receipts.py   # then, in a second terminal: bitabu claims",
        "  bitabu stage close                # drafts the stage document from the log and git",
    ])
