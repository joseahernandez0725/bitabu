"""A task counts as reviewed only when a commit changed its own lines in tasks.md.

Found in the paired real-chat measurement: commits that ticked *other* tasks in the same
tasks.md made BitaBu treat every task of that spec as reviewed, and it missed stale tasks.
"""
from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from bitabu import queries, specs
from bitabu.build import build
from bitabu.relate_client import Relate
from test_build import git, write

TASKS = """\
# Implementation Plan

- [{a}] 1. Weekly job in `src/job.py`
  - details of task 1
- [{b}] 2. Quiet hours in `src/quiet.py`
- [ ] 3. Docs
"""


class RevisitTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        repo = cls.repo = Path(cls.tmp.name) / "v-repo"
        repo.mkdir()
        git(repo, "init", "-q", "-b", "main")
        write(repo, "specs/jobs/requirements.md", "# Requirements\n")
        write(repo, "specs/jobs/tasks.md", TASKS.format(a=" ", b=" "))
        write(repo, "src/job.py", "A = 1\n")
        write(repo, "src/quiet.py", "Q = 1\n")
        git(repo, "add", "-A")
        git(repo, "commit", "-qm", "c1 start")
        write(repo, "src/job.py", "A = 2\n")
        write(repo, "specs/jobs/tasks.md", TASKS.format(a="x", b=" "))
        git(repo, "add", "-A")
        git(repo, "commit", "-qm", "c2 task 1 done")
        # c3 changes task 1's code AND ticks task 2 in the same tasks.md: task 1 was NOT reviewed
        write(repo, "src/job.py", "A = 3\n")
        write(repo, "src/quiet.py", "Q = 2\n")
        write(repo, "specs/jobs/tasks.md", TASKS.format(a="x", b="x"))
        git(repo, "add", "-A")
        git(repo, "commit", "-qm", "c3 job change while closing task 2")
        cls.c3 = git(repo, "rev-parse", "HEAD").strip()
        cls.graph = Path(cls.tmp.name) / "graph"
        build(repo, cls.graph, importer="builtin")

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def stale(self) -> list[str]:
        with Relate(self.graph, read_only=True) as db:
            return [r["task"] for r in queries.stale_tasks(db)]

    def test_spans_and_revisits(self):
        spans = specs.task_spans(TASKS.format(a=" ", b=" "))
        self.assertEqual(spans, [(3, 4, "1"), (5, 5, "2"), (6, 6, "3")])
        revisited = {(subject_sha, n) for subject_sha, n in specs.revisits(self.repo, "specs/jobs/tasks.md")}
        by_number = {}
        for sha, n in revisited:
            by_number.setdefault(n, set()).add(sha)
        self.assertIn(self.c3, by_number["2"])          # c3 ticked task 2…
        self.assertNotIn(self.c3, by_number["1"])       # …and did not touch task 1's lines

    def test_other_task_edits_do_not_count_as_review(self):
        self.assertEqual(self.stale(), ["jobs/1"])

    def test_editing_the_task_itself_is_a_review(self):
        write(self.repo, "specs/jobs/tasks.md",
              TASKS.format(a="x", b="x").replace("  - details of task 1", "  - details of task 1, A is now 3"))
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-qm", "c4 review task 1")
        graph = Path(self.tmp.name) / "graph2"
        build(self.repo, graph, importer="builtin")
        with Relate(graph, read_only=True) as db:
            self.assertEqual([r["task"] for r in queries.stale_tasks(db)], [])


class DeletedTasksTests(unittest.TestCase):
    def test_a_tasks_file_deleted_and_written_again(self):
        """Found on a public repository (j5ik2o/takt-sdd): `build` stopped at the commit without the file."""
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "d-repo"
            repo.mkdir()
            git(repo, "init", "-q", "-b", "main")
            for n, text in enumerate((TASKS.format(a=" ", b=" "), None, TASKS.format(a="x", b=" "))):
                if text is None:
                    (repo / "specs/jobs/tasks.md").unlink()
                else:
                    write(repo, "specs/jobs/tasks.md", text)
                git(repo, "add", "-A")
                git(repo, "commit", "-qm", f"c{n}")
            self.assertEqual(len(set(specs.git(repo, "log", "--format=%H").split())), 3)
            build(repo, Path(tmp) / "graph")
            with Relate(Path(tmp) / "graph", read_only=True) as db:
                rows = db.read("MATCH (t:Task {key: 'jobs/1'})-[:COMPLETED_IN]->(c:Commit) RETURN c.subject AS s")
            self.assertEqual([r["s"] for r in rows], ["c2"])


if __name__ == "__main__":
    unittest.main()
