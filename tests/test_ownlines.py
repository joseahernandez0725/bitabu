"""Stale tasks judged by their own lines (ownlines.py), on a tiny invented repo made by the test."""
from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from bitabu import queries
from bitabu.build import build
from bitabu.relate_client import Relate
from test_build import git, write

TASKS = """\
# Implementation Plan

- [ ] 1. Own lines in `src/own.py`
- [ ] 2. Other lines in `src/other.py`
- [ ] 3. Spacing in `src/spacing.py`
- [ ] 4. Shared A in `src/shared.py`
- [ ] 5. Shared B in `src/shared.py`
"""

OLD = "def old():\n    return 'old'\n"


def commit(repo: Path, message: str, files: dict[str, str]) -> None:
    for rel, text in files.items():
        write(repo, rel, text)
    git(repo, "add", "-A")
    git(repo, "commit", "-qm", message)


def tick(text: str, *keys: str) -> str:
    for key in keys:
        text = text.replace(f"- [ ] {key}.", f"- [x] {key}.")
    return text


def make_repo(root: Path) -> Path:
    repo = root / "own-lines"
    repo.mkdir()
    git(repo, "init", "-q", "-b", "main")
    # code that was there before the spec: never a task's own lines
    commit(repo, "code before the spec", {"src/other.py": OLD, "src/spacing.py": OLD, "src/own.py": OLD,
                                           "src/shared.py": OLD})
    commit(repo, "spec", {"specs/s/requirements.md": "# Requirements\n", "specs/s/tasks.md": TASKS})
    tasks = TASKS
    tasks = tick(tasks, "1")
    commit(repo, "task 1", {"specs/s/tasks.md": tasks, "src/own.py": OLD + "def mine():\n    return 1\n"})
    tasks = tick(tasks, "2")
    commit(repo, "task 2", {"specs/s/tasks.md": tasks, "src/other.py": OLD + "def mine():\n    return 2\n"})
    tasks = tick(tasks, "3")
    commit(repo, "task 3", {"specs/s/tasks.md": tasks, "src/spacing.py": OLD + "def mine():\n    return 3\n"})
    tasks = tick(tasks, "4", "5")
    commit(repo, "tasks 4 and 5", {"specs/s/tasks.md": tasks, "src/shared.py": OLD + "def both():\n    return 45\n"})
    # later changes, none of them touching tasks.md
    commit(repo, "later", {
        "src/own.py": OLD + "def mine():\n    return 10\n",                    # one of task 1's lines
        "src/other.py": "def old():\n    return 'new'\n" + "def mine():\n    return 2\n\ndef added():\n    pass\n",
        "src/spacing.py": OLD + "def mine():\n        return 3\n",              # re-indented only
        "src/shared.py": OLD + "def both():\n    return 99\n",
    })
    return repo


class OwnLinesTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.repo = make_repo(Path(cls.tmp.name))
        cls.graph = Path(cls.tmp.name) / "graph"
        cls.result = build(cls.repo, cls.graph, importer="builtin")
        with Relate(cls.graph, read_only=True) as db:
            cls.rows = {r["task"]: r for r in queries.stale_tasks(db)}

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def file(self, task):
        (f,) = self.rows[f"s/{task}"]["files"]
        return f

    def test_every_task_is_still_stale(self):
        self.assertEqual(sorted(self.rows), ["s/1", "s/2", "s/3", "s/4", "s/5"])

    def test_own_lines_changed(self):
        f = self.file("1")
        self.assertEqual((f["own_lines"], f["own_changed"]), (2, 1))
        self.assertEqual(queries.task_group(self.rows["s/1"]), 0)

    def test_only_other_lines_changed(self):
        f = self.file("2")
        self.assertEqual((f["own_lines"], f["own_changed"]), (2, 0))
        self.assertGreaterEqual(f["other_changed"], 1)
        self.assertEqual(queries.task_group(self.rows["s/2"]), 2)

    def test_spacing_does_not_count(self):
        f = self.file("3")
        self.assertEqual((f["own_changed"], f["other_changed"]), (0, 0))
        self.assertEqual(queries.task_group(self.rows["s/3"]), 3)

    def test_shared_commit_is_its_own_group(self):
        self.assertEqual(self.file("4")["shared"], 2)
        self.assertEqual(queries.task_group(self.rows["s/4"]), 1)

    def test_text_lists_the_most_serious_first(self):
        text = queries.format_stale_tasks(list(self.rows.values()))
        headings = [line for line in text.splitlines() if line.startswith("Tasks ")]
        self.assertEqual([h.rsplit(" (", 1)[0] for h in headings], [g for g in queries.GROUPS])
        self.assertIn("1 of the task's 2 lines changed", text)
        self.assertIn("the task's 2 lines did not change", text)
        self.assertIn("only spacing, comments or the order of lines changed", text)
        self.assertIn("By how serious: 1 own lines changed; 2 ticked in a shared commit; 1 only other parts changed; "
                      "1 only spacing, comments or order changed.", text)
        self.assertIn("Every task listed is stale", text)
        self.assertLess(text.index("s/1"), text.index("s/4"))
        self.assertLess(text.index("s/4"), text.index("s/2"))
        self.assertLess(text.index("s/2"), text.index("s/3"))

    def test_build_reports_it(self):
        self.assertEqual(self.result["own_lines"]["pairs_judged"], 5)


if __name__ == "__main__":
    unittest.main()
