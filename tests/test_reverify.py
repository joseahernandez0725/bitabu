"""`bitabu stale --rerun`: each stale task's own verification command, run again (with a fake runner here)."""
from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from bitabu import brief
from bitabu.build import build
from test_build import git, write

REQS = "# Requirements\n\n### Requirement 1: Shop\n\n#### Acceptance Criteria\n\n1. THE shop SHALL sell.\n"


def tasks(done: str) -> str:
    return ("# Tasks\n\n"
            f"- [{done}] 1. A in `src/a.py`\n  - _Requirements: 1.1_; verify: `check-ok`\n"
            f"- [{done}] 2. B in `src/b.py`\n  - _Requirements: 1.1_; verify: `check-ok`\n"
            f"- [{done}] 3. C in `src/c.py`\n  - _Requirements: 1.1_; verify: `check-bad`\n"
            f"- [{done}] 4. D in `src/d.py`\n  - _Requirements: 1.1_\n")


def build_repo(root: Path, stale: bool) -> tuple[Path, Path]:
    repo = root / ("stale-repo" if stale else "fresh-repo")
    repo.mkdir()
    git(repo, "init", "-q", "-b", "main")
    write(repo, "specs/shop/requirements.md", REQS)
    write(repo, "specs/shop/tasks.md", tasks(" "))
    for name in "abcd":
        write(repo, f"src/{name}.py", f"{name.upper()} = 1\n")
    git(repo, "add", "-A")
    git(repo, "commit", "-qm", "skeleton")
    for name in "abcd":
        write(repo, f"src/{name}.py", f"{name.upper()} = 2\n")
    write(repo, "specs/shop/tasks.md", tasks("x"))
    git(repo, "add", "-A")
    git(repo, "commit", "-qm", "all four tasks")
    if stale:
        for name in "abcd":
            write(repo, f"src/{name}.py", f"{name.upper()} = 3\n")
        git(repo, "add", "-A")
        git(repo, "commit", "-qm", "later change to every file")
    graph = root / f"graph-{repo.name}"
    build(repo, graph, importer="builtin")
    return repo, graph


class ReverifyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.repo, cls.graph = build_repo(Path(cls.tmp.name), stale=True)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_each_command_runs_once_and_a_failure_is_said(self):
        calls: list[str] = []

        def run(repo, command):
            calls.append(command)
            return (brief.Check("ok", f"`{command}` passed") if command == "check-ok"
                    else brief.Check("failed", f"`{command}` failed (exit 1)", "AssertionError: totals"))

        results = brief.reverify_stale(self.repo, self.graph, run=run)
        self.assertEqual(sorted(calls), ["check-bad", "check-ok"])               # tasks 1 and 2 share one run
        states = {r["task"]: c.state for r, c in results}
        self.assertEqual(states, {"shop/1": "ok", "shop/2": "ok", "shop/3": "failed", "shop/4": "check"})
        text, ok = brief.format_reverify(results)
        self.assertFalse(ok)
        self.assertIn("FAILED shop/3 — no longer passes: look at its code", text)
        self.assertIn("ok     shop/1 — still passes: re-read its wording", text)
        self.assertIn("check  shop/4 — shop/4 has no verify command of its own", text)
        self.assertIn("AssertionError: totals", text)

    def test_no_stale_task(self):
        repo, graph = build_repo(Path(self.tmp.name), stale=False)
        calls: list[str] = []
        results = brief.reverify_stale(repo, graph, run=lambda r, c: calls.append(c))
        self.assertEqual((results, calls), ([], []))
        self.assertEqual(brief.format_reverify(results), ("No stale task to re-run.", True))


if __name__ == "__main__":
    unittest.main()
