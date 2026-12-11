"""A task that names no file yet: the files done tasks with similar words changed (a Relate full-text index on the
tasks and their IMPLEMENTED_IN), in its brief, when it is taken, and with `bitabu routes`."""
from __future__ import annotations

import datetime
import tempfile
import unittest
from pathlib import Path

from bitabu import brief, coord, queries, writer
from bitabu.relate_client import Relate
from test_build import git, write

A = "aaaa1111-session-a"
REQS = "# Requirements\n\n### Requirement 1: Shop\n\n#### Acceptance Criteria\n\n1. THE shop SHALL sell.\n"


def tasks(t1: str = " ", t3: str = " ") -> str:
    return ("# Tasks\n\n"
            f"- [{t1}] 1. Print receipts in `src/receipts.py`\n  - _Requirements: 1.1_\n"
            "- [ ] 2. Show receipts with totals\n  - _Requirements: 1.1_\n"
            f"- [{t3}] 3. Totals of receipts in `src/totals.py`\n  - _Requirements: 1.1_\n"
            "- [ ] 4. Archive old invoices\n  - _Requirements: 1.1_\n"
            "- [ ] 5. Receipts layout in `src/layout.py`\n  - _Requirements: 1.1_\n")


class RoutesTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from bitabu.build import build
        cls.tmp = tempfile.TemporaryDirectory()
        cls.repo = Path(cls.tmp.name) / "routes-repo"
        cls.repo.mkdir()
        git(cls.repo, "init", "-q", "-b", "main")
        write(cls.repo, "specs/shop/requirements.md", REQS)
        write(cls.repo, "specs/shop/tasks.md", tasks())
        for name in ("receipts", "totals", "layout"):
            write(cls.repo, f"src/{name}.py", f"{name.upper()} = 1\n")
        git(cls.repo, "add", "-A")
        git(cls.repo, "commit", "-qm", "skeleton")
        write(cls.repo, "src/receipts.py", "RECEIPTS = 2\n")
        write(cls.repo, "specs/shop/tasks.md", tasks(t1="x"))
        git(cls.repo, "add", "-A")
        git(cls.repo, "commit", "-qm", "task 1: print receipts")
        cls.between = git(cls.repo, "log", "-1", "--format=%aI").strip()
        write(cls.repo, "src/totals.py", "TOTALS = 2\n")
        write(cls.repo, "specs/shop/tasks.md", tasks(t1="x", t3="x"))
        git(cls.repo, "add", "-A")
        git(cls.repo, "commit", "-qm", "task 3: totals")                              # a day after task 1
        cls.graph = Path(cls.tmp.name) / "graph"
        build(cls.repo, cls.graph, importer="builtin")

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def tearDown(self):
        coord.store_path(self.repo).unlink(missing_ok=True)

    def test_brief_of_a_task_that_names_no_file(self):
        b = brief.make(self.repo, self.graph, "shop/2")
        self.assertEqual(b.routes, [])                                       # suggestions, never routes
        self.assertEqual(sorted(b.likely), [("src/receipts.py", ["shop/1"]), ("src/totals.py", ["shop/3"])])
        text = brief.format_brief(b)
        self.assertIn("  likely files: ", text)
        self.assertIn("src/receipts.py (like shop/1)", text)
        self.assertNotIn("src/layout.py", text)                               # an open task suggests nothing

    def test_taking_it_without_files_names_them_and_takes_nothing(self):
        with self.assertRaises(writer.LogError) as err:
            brief.take(self.repo, self.graph, A, "shop/2", [])
        self.assertIn("src/receipts.py (like shop/1)", str(err.exception))
        self.assertEqual(coord.load(self.repo)["claims"], [])
        with self.assertRaises(writer.LogError) as named:                        # work named in a few words
            brief.take(self.repo, self.graph, A, "print the receipts again", [])
        self.assertIn("src/receipts.py", str(named.exception))

    def test_no_words_in_common_keeps_todays_text(self):
        b = brief.make(self.repo, self.graph, "shop/4")
        self.assertEqual(b.likely, [])
        self.assertIn("(the task names no file; claim the files you edit)", brief.format_brief(b))

    def test_a_task_with_routes_gets_no_suggestions_and_never_itself(self):
        self.assertEqual(brief.make(self.repo, self.graph, "shop/5").likely, [])
        with Relate(self.graph, read_only=True) as db:
            words = queries.search_words("Print receipts", 10)
            self.assertNotIn("shop/1", [t for _, because in brief.similar_files(db, words, "shop/1")
                                        for t in because])

    def test_before_leaves_out_tasks_done_later(self):
        done_1 = datetime.datetime.fromisoformat(self.between.replace("Z", "+00:00"))     # 3.10 has no "Z"
        noon_after_task_1 = (done_1 + datetime.timedelta(hours=12)).isoformat()
        with Relate(self.graph, read_only=True) as db:
            words = queries.search_words("receipts totals", 10)
            self.assertEqual([f for f, _ in brief.similar_files(db, words, before=noon_after_task_1)],
                             ["src/receipts.py"])                         # task 3 was done the next day
            self.assertEqual(sorted(f for f, _ in brief.similar_files(db, words)),
                             ["src/receipts.py", "src/totals.py"])

if __name__ == "__main__":
    unittest.main()
