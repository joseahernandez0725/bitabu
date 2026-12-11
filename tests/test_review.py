"""`bitabu pr`: what a branch means for the plan, kept to the pull request's own commits and files."""
from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from bitabu import review
from bitabu.build import build
from bitabu.demo import entry
from bitabu.relate_client import Relate
from test_build import git, write

REQS = "# Requirements\n\n### Requirement 1: Totals\n\n#### Acceptance Criteria\n\n1. THE total SHALL add up.\n"


def tasks(done: str) -> str:
    return f"# Tasks\n\n- [{done}] 1. Totals in `src/a.py`\n  - _Requirements: 1.1_\n"


class ReviewTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.repo = Path(cls.tmp.name) / "pr-repo"
        cls.repo.mkdir()
        r = cls.repo
        git(r, "init", "-q", "-b", "main")
        write(r, "specs/shop/requirements.md", REQS)
        write(r, "specs/shop/tasks.md", tasks(" "))
        write(r, "src/a.py", "A = 1\n")
        write(r, "src/b.py", "B = 1\n")
        write(r, "src/c.py", "C = 1\n")
        git(r, "add", "-A")
        git(r, "commit", "-qm", "skeleton")                                   # a and b together, once
        write(r, "src/a.py", "A = 2\n")
        write(r, "src/b.py", "B = 2\n")
        write(r, "specs/shop/tasks.md", tasks("x"))
        write(r, "docs/a.md", "# A\n\nThe totals live in `src/a.py`.\n")
        write(r, *entry("stage", "stages", "stage-01-shop", "open", "STAGE_01", [], "STAGE_01 opened: shop",
                        "2026-01-01", machine="m"))
        write(r, *entry("pitfall", "pitfalls", "totals-in-cents", "confirmed", "STAGE_01", ["src/a.py"],
                        "Totals are in cents; never divide by 100 as floats.", "2026-01-01", machine="m"))
        git(r, "add", "-A")
        git(r, "commit", "-qm", "task 1: totals")                             # a and b together, twice
        write(r, "src/c.py", "C = 2\n")
        git(r, "add", "-A")
        git(r, "commit", "-qm", "c on main")                                  # an old change, not in the branch
        git(r, "checkout", "-q", "-b", "feature")
        write(r, "src/a.py", "A = 3\n")
        git(r, "add", "-A")
        git(r, "commit", "-qm", "feature: change the totals")
        cls.graph = Path(cls.tmp.name) / "graph"
        build(r, cls.graph, importer="builtin")
        cls.db = Relate(cls.graph, read_only=True)

    @classmethod
    def tearDownClass(cls):
        cls.db.close()
        cls.tmp.cleanup()

    def test_what_the_branch_leaves_behind(self):
        r = review.report(self.db, self.repo, "main", "feature")
        self.assertEqual(r["files"], ["src/a.py"])
        self.assertEqual(r["commits"], 1)
        self.assertEqual([t["task"] for t in r["stale_tasks"]], ["shop/1"])
        self.assertEqual([d["doc"].split("/", 1)[1] for d in r["stale_docs"]], ["docs/a.md"])
        self.assertIn("Totals are in cents", " ".join(e["text"] for e in r["read_first"]))
        self.assertEqual(r["coupled"], [("src/b.py", 2)])
        self.assertEqual(r["ticked"], [])
        text = review.format_markdown(r)
        self.assertTrue(text.startswith(review.MARK + "\n"))
        self.assertIn("`shop/1`", text)
        self.assertIn("`docs/a.md` mentions `src/a.py`", text)
        self.assertNotIn("@", text)                                          # names only, never e-mails

    def test_old_commits_on_main_do_not_count(self):
        r = review.report(self.db, self.repo, "main", "feature")
        changes = [c["sha"] for t in r["stale_tasks"] for f in t["files"] for c in f["changes"]]
        self.assertEqual(changes, [git(self.repo, "rev-parse", "feature").strip()])

    def test_a_branch_that_touches_nothing_of_the_plan(self):
        r = review.report(self.db, self.repo, "feature", "feature")
        self.assertIn("Nothing in the plan or the log depends on what this pull request changes.",
                      review.format_markdown(r))


if __name__ == "__main__":
    unittest.main()
