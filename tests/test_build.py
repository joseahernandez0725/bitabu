"""Tests on a tiny invented repo created by the test itself (no real project data)."""
from __future__ import annotations

import os
import subprocess
import tempfile
import textwrap
import unittest
from pathlib import Path

from organized_work import specs
from organized_work.build import build
from organized_work.relate_client import Relate

REQUIREMENTS = """\
# Requirements Document

## Requirements

### Requirement 1: Weekly reminder

**User Story:** As an owner, I want a reminder, so that I send my numbers.

#### Acceptance Criteria

1. THE reminder SHALL go out on Monday.
2. THE reminder SHALL name the open period
   and nothing else.

### Requirement 2: Quiet hours

#### Acceptance Criteria

1. THE reminder SHALL never go out at night.
"""

TASKS_OPEN = """\
# Implementation Plan

- [ ] 1. Reminder job
  - [ ] 1.1 Send on Monday in `src/reminder.py`
    - _Requirements: 1.1 to 1.2_
  - [ ] 1.2 Quiet hours
    - _Requirements: 2.1_
- [ ] 2. Docs
"""


_day = [0]


def git(repo: Path, *args: str) -> str:
    if args[0] == "commit":
        _day[0] += 1
    date = f"2026-11-{_day[0] or 1:02d}T10:00:00+00:00"
    env = {**os.environ, "GIT_AUTHOR_DATE": date, "GIT_COMMITTER_DATE": date}
    return subprocess.run(["git", "-c", "user.name=Test", "-c", "user.email=test@example.invalid",
                           "-c", "core.autocrlf=false", "-C", str(repo), *args],
                          capture_output=True, check=True, text=True, env=env).stdout


def write(repo: Path, rel: str, text: str) -> None:
    path = repo / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(textwrap.dedent(text), encoding="utf-8", newline="\n")


def make_repo(root: Path) -> Path:
    repo = root / "demo-repo"
    repo.mkdir()
    git(repo, "init", "-q", "-b", "main")
    write(repo, "specs/reminders/requirements.md", REQUIREMENTS)
    write(repo, "specs/reminders/design.md", "# Design\n\nThe job lives in `src/reminder.py`.\n")
    write(repo, "specs/reminders/tasks.md", TASKS_OPEN)
    write(repo, "src/reminder.py", "def send():\n    return 'monday'\n")
    write(repo, "src/quiet.py", "NIGHT = range(22, 24)\n")
    write(repo, "docs/guide.md", "# Guide\n\nSee [the job](../src/reminder.py) and src/quiet.py.\n")
    git(repo, "add", "-A")
    git(repo, "commit", "-qm", "spec and skeleton")
    # task 1.1 done together with its code
    write(repo, "src/reminder.py", "def send(day='monday'):\n    return day\n")
    write(repo, "specs/reminders/tasks.md", TASKS_OPEN.replace("- [ ] 1.1", "- [x] 1.1"))
    git(repo, "add", "-A")
    git(repo, "commit", "-qm", "task 1.1: send on Monday")
    # later change outside the spec work
    write(repo, "src/reminder.py", "def send(day='monday'):\n    return [day, 'tuesday']\n")
    git(repo, "add", "-A")
    git(repo, "commit", "-qm", "also send on Tuesday")
    return repo


class ParsingTests(unittest.TestCase):
    def test_requirements_and_criteria(self):
        reqs = specs.parse_requirements(REQUIREMENTS)
        self.assertEqual(list(reqs), ["1", "2"])
        self.assertEqual(reqs["1"].title, "Weekly reminder")
        self.assertEqual(reqs["1"].criteria["1.2"], "THE reminder SHALL name the open period and nothing else.")
        self.assertIn("2.1", reqs["2"].criteria)

    def test_tasks_and_refs(self):
        tasks = specs.parse_tasks(TASKS_OPEN)
        self.assertEqual(list(tasks), ["1", "1.1", "1.2", "2"])
        self.assertEqual(tasks["1.1"].parent, "1")
        self.assertEqual(specs.requirement_refs(tasks["1.1"].text), ["1.1", "1.2"])
        self.assertEqual(specs.requirement_refs("_Requirements: 4.1 to 4.3, 4.8, 5_"),
                         ["4.1", "4.2", "4.3", "4.8", "5"])

    def test_path_resolution(self):
        r = specs.PathResolver({"src/reminder.py", "src/quiet.py", "docs/guide.md", "a/src/x.py", "b/src/x.py"})
        self.assertEqual(r.resolve("../src/reminder.py", "docs"), "src/reminder.py")
        self.assertEqual(r.resolve("./src/quiet.py:12", ""), "src/quiet.py")
        self.assertEqual(r.resolve("reminder.py", "docs"), None)  # bare name: too ambiguous
        self.assertEqual(r.resolve("src/x.py", ""), None)          # two candidates
        self.assertEqual(r.resolve("src/", ""), None)              # folders are not files


class BuildTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        root = Path(cls.tmp.name)
        cls.repo = make_repo(root)
        cls.graph = root / "graph"
        cls.result = build(cls.repo, cls.graph, importer="builtin")
        cls.db = Relate(cls.graph, read_only=True)

    @classmethod
    def tearDownClass(cls):
        cls.db.close()
        cls.tmp.cleanup()

    def one(self, statement: str, **params):
        rows = self.db.read(statement, **params)
        self.assertEqual(len(rows), 1, rows)
        return rows[0]

    def test_git_schema_matches_git_to_graph(self):
        self.assertEqual(self.result["git"]["commits"], 3)
        row = self.one("MATCH (c:Commit)-[:TOUCHED]->(f:File {path: 'demo-repo/src/reminder.py'}) "
                       "RETURN count(c) AS n")
        self.assertEqual(row["n"], 3)
        row = self.one("MATCH (:File {path: 'demo-repo/src/quiet.py'})-[r:CO_CHANGED]-"
                       "(:File {path: 'demo-repo/src/reminder.py'}) RETURN r.count AS n")
        self.assertEqual(row["n"], 1)
        row = self.one("MATCH (p:Person)-[:AUTHORED]->(c:Commit) RETURN p.email AS e, count(c) AS n")
        self.assertEqual(row, {"e": "test@example.invalid", "n": 3})

    def test_spec_requirements_tasks(self):
        row = self.one("MATCH (s:Spec {name: 'reminders'}) "
                       "OPTIONAL MATCH (s)-[:HAS_REQUIREMENT]->(r) WITH s, count(r) AS reqs "
                       "OPTIONAL MATCH (s)-[:HAS_TASK]->(t) RETURN reqs, count(t) AS tasks")
        self.assertEqual(row, {"reqs": 5, "tasks": 4})
        rows = self.db.read("MATCH (:Task {key: 'reminders/1.1'})-[:COVERS]->(r) RETURN r.key AS k ORDER BY k")
        self.assertEqual([r["k"] for r in rows], ["reminders/1.1", "reminders/1.2"])

    def test_doc_mentions_are_relative_aware(self):
        rows = self.db.read("MATCH (:Doc {path: 'demo-repo/docs/guide.md'})-[:MENTIONS]->(f) "
                            "RETURN f.path AS p ORDER BY p")
        self.assertEqual([r["p"] for r in rows], ["demo-repo/src/quiet.py", "demo-repo/src/reminder.py"])

    def test_task_completed_and_implemented(self):
        row = self.one("MATCH (t:Task {key: 'reminders/1.1'})-[:COMPLETED_IN]->(c:Commit) "
                       "RETURN c.subject AS s")
        self.assertEqual(row["s"], "task 1.1: send on Monday")
        row = self.one("MATCH (:Task {key: 'reminders/1.1'})-[r:IMPLEMENTED_IN]->"
                       "(:File {path: 'demo-repo/src/reminder.py'}) "
                       "RETURN r.via_commit AS c, r.via_mention AS m")
        self.assertEqual(row, {"c": True, "m": True})

    def test_the_question_the_product_answers(self):
        """A done task whose code changed after it was ticked, with the commit that did it."""
        rows = self.db.read(
            "MATCH (t:Task)-[:COMPLETED_IN]->(done:Commit), (t)-[:IMPLEMENTED_IN]->(f:File)"
            "<-[:TOUCHED]-(later:Commit) WHERE later.authored_at >= done.authored_at AND later <> done "
            "RETURN t.key AS task, f.path AS file, later.subject AS changed_by")
        self.assertEqual(rows, [{"task": "reminders/1.1", "file": "demo-repo/src/reminder.py",
                                 "changed_by": "also send on Tuesday"}])


if __name__ == "__main__":
    unittest.main()
