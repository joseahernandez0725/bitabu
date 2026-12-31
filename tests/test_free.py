"""`bitabu free` / free_tasks: the live board enters the Cypher query as a parameter, on the demo's graph."""
from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from bitabu import coord, demo, queries
from bitabu.build import build, default_graph
from bitabu.relate_client import Relate

A, B = "aaaa1111-session-a", "bbbb2222-session-b"


class FreeTasksTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.repo = demo.create(Path(cls.tmp.name) / "bitabu-demo")
        build(cls.repo, default_graph(cls.repo), importer="builtin")
        cls.db = Relate(default_graph(cls.repo), read_only=True)

    @classmethod
    def tearDownClass(cls):
        cls.db.close()
        cls.tmp.cleanup()

    def tearDown(self):
        coord.store_path(self.repo).unlink(missing_ok=True)

    def free(self, exclude: str = "") -> dict:
        rows = queries.free_tasks(self.db, self.repo.name, coord.live_claims(self.repo, exclude=exclude))
        return {r["task"]: r for r in rows}

    def test_without_chats_both_open_tasks_are_free(self):
        rows = self.free()
        self.assertEqual(sorted(rows), ["checkout/3", "checkout/5"])
        self.assertEqual(rows["checkout/3"]["files"], ["src/receipts.py"])
        self.assertTrue(all(not (r["taken"] or r["held"] or r["held_near"]) for r in rows.values()))
        self.assertIn("2 open tasks, 2 with nothing in the way.",
                      queries.format_free_tasks(list(rows.values())))

    def test_a_taken_task_and_the_file_that_changes_with_the_other(self):
        coord.claim(self.repo, A, "checkout/5", ["src/report.py"])
        rows = self.free()
        self.assertEqual([c["who"] for c in rows["checkout/5"]["taken"]], [coord.label(coord.load(self.repo), A)])
        self.assertEqual([(c["file"], c["task"]) for c in rows["checkout/3"]["held_near"]],
                         [("src/report.py", "checkout/5")])
        self.assertEqual(rows["checkout/3"]["held"], [])
        ordered = queries.free_tasks(self.db, self.repo.name, coord.live_claims(self.repo))
        text = queries.format_free_tasks(ordered)
        self.assertIn("src/report.py, which usually changes with its files, is held by", text)
        self.assertIn("checkout/5 — Daily report in `src/report.py`: taken by", text)
        self.assertEqual(self.free(exclude=A)["checkout/5"]["taken"], [])          # its own claims do not count

    def test_a_chat_that_only_edits_a_file_of_the_task(self):
        coord.claim(self.repo, B, coord.EDIT_LEASE, ["src/receipts.py"])
        held = self.free()["checkout/3"]["held"]
        self.assertEqual([(c["file"], c["task"]) for c in held], [("src/receipts.py", coord.EDIT_LEASE)])

    def test_a_chat_that_left_does_not_count(self):
        coord.claim(self.repo, A, "checkout/5", ["src/report.py"])
        coord.end(self.repo, A)
        self.assertEqual(self.free()["checkout/5"]["taken"], [])

    def test_a_held_folder_is_in_the_way_of_its_files(self):
        coord.claim(self.repo, A, "tidy up", ["src/"])
        rows = self.free()
        self.assertEqual([c["file"] for c in rows["checkout/3"]["held"]], ["src/"])
        self.assertEqual([c["file"] for c in rows["checkout/5"]["held"]], ["src/"])

    def test_unknown_files_and_windows_paths(self):
        coord.claim(self.repo, A, "new work", ["src/brand_new.py"])                  # not in the graph yet
        coord.claim(self.repo, B, "checkout/5", ["src\\report.py"])                  # stored normalised
        rows = self.free()
        self.assertEqual([c["file"] for c in rows["checkout/3"]["held_near"]], ["src/report.py"])


if __name__ == "__main__":
    unittest.main()
