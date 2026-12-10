"""`bitabu demo`: the invented sample repo behaves as the README says, on any machine."""
from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from bitabu import demo, queries, worklog
from bitabu.build import build, default_graph
from bitabu.relate_client import Relate


class DemoTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.repo = demo.create(Path(cls.tmp.name) / "bitabu-demo")
        cls.result = build(cls.repo, default_graph(cls.repo), importer="builtin")
        cls.db = Relate(default_graph(cls.repo), read_only=True)

    @classmethod
    def tearDownClass(cls):
        cls.db.close()
        cls.tmp.cleanup()

    def test_receipts_and_report_change_together(self):
        # the two open tasks foresee each other's file (improvement 3); added last, so README commit ids stay
        rows = self.db.read("MATCH (a:File)-[r:CO_CHANGED]-(b:File) WHERE r.count >= 2 AND a.path < b.path "
                            "AND a.path ENDS WITH '.py' AND b.path ENDS WITH '.py' "
                            "RETURN a.path AS a, b.path AS b, r.count AS n")
        self.assertEqual(rows, [{"a": "bitabu-demo/src/receipts.py", "b": "bitabu-demo/src/report.py", "n": 2}])
        ids = subprocess.run(["git", "-C", str(self.repo), "log", "--format=%h"], capture_output=True, text=True).stdout
        self.assertIn("4575df5", ids.split())
        self.assertIn("7859db0", ids.split())

    def test_task_2_is_stale_and_task_4_was_revisited(self):
        rows = queries.stale_tasks(self.db)
        self.assertEqual([r["task"] for r in rows], ["checkout/2"])
        self.assertEqual(rows[0]["files"][0]["changes"][-1]["subject"], "payments: optional tip added to the charge")
        revisited = self.db.read("MATCH (c:Commit)-[:REVISITED]->(:Task {key: 'checkout/4'}) RETURN c.subject AS s")
        self.assertIn("refunds carry a reason; task 4 updated", [r["s"] for r in revisited])

    def test_payments_doc_is_stale(self):
        docs = {r["doc"]: r for r in queries.stale_docs(self.db)}
        self.assertIn("bitabu-demo/docs/payments.md", docs)

    def test_context_brings_the_pitfall_first(self):
        text = queries.format_context(queries.context_for(self.db, "bitabu-demo", "src/payments.py"))
        self.assertLess(text.index("Never round before tax"), text.index("checkout/2 [done]"))
        self.assertIn("docs/payments.md (doc) — may be stale", text)
        self.assertIn("Never round before tax: add tax to the subtotal, then round once. "
                      "[2026-11-02-demo-laptop-never-round-before-tax, written by Demo Author]", text)
        self.assertIn("Who knows it (most commits on it):\n- Demo Author: 3 commits, latest 2026-11-06", text)

    def test_two_people_know_receipts(self):
        text = queries.format_context(queries.context_for(self.db, "bitabu-demo", "src/receipts.py"))
        self.assertIn("Who knows it (most commits on it):\n- Demo Author: 2 commits, latest 2026-11-08\n"
                      "- Sam Rivera: 1 commit, latest 2026-11-10", text)
        self.assertIn("[2026-11-10-sam-desktop-receipts-format-cents, written by Sam Rivera]", text)

    def test_log_is_clean_with_one_open_stage(self):
        wl, issues = worklog.check(self.repo)
        self.assertEqual([str(i) for i in issues if i.level != "note"], [])
        self.assertEqual(len(wl.entries), 10)
        self.assertEqual(wl.closed_stages(), {"STAGE_01", "STAGE_02B"})   # STAGE_02B: the second person's

    def test_same_history_on_every_machine(self):
        """Fixed dates and author: the commit ids printed in the README are the same everywhere."""
        other = demo.create(Path(self.tmp.name) / "again" / "bitabu-demo")
        head = lambda r: subprocess.run(["git", "-C", str(r), "rev-parse", "HEAD"],  # noqa: E731
                                        capture_output=True, text=True).stdout
        self.assertEqual(head(self.repo), head(other))

    def test_command_refuses_then_recreates(self):
        env = {**os.environ, "PYTHONPATH": str(Path(__file__).resolve().parents[1] / "src"),
               "PYTHONIOENCODING": "utf-8"}   # paths with accents in messages, on Windows consoles
        folder = Path(self.tmp.name) / "cli"
        folder.mkdir()
        run = lambda *a: subprocess.run([sys.executable, "-m", "bitabu.cli", "demo", *a], cwd=folder,  # noqa: E731
                                        capture_output=True, text=True, encoding="utf-8", env=env)
        first = run()
        self.assertEqual(first.returncode, 0, first.stderr)
        self.assertIn("Demo ready in bitabu-demo", first.stdout)
        self.assertIn("bitabu stale", first.stdout)
        self.assertEqual(run().returncode, 1)                       # exists: clear error, nothing deleted
        self.assertEqual(run("--force").returncode, 0)              # demo folder: recreated
        (folder / "not-a-demo").mkdir()
        refused = run("not-a-demo", "--force")
        self.assertEqual(refused.returncode, 1)
        self.assertIn("is not a BitaBu demo", refused.stderr)        # never deletes a folder it did not create


if __name__ == "__main__":
    unittest.main()
