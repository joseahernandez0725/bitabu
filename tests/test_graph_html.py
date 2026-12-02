"""`bitabu graph --html` on `bitabu demo`: one offline file whose data says what the view will draw."""
from __future__ import annotations

import json
import re
import tempfile
import unittest
from pathlib import Path

from bitabu import demo, graph_html, view_data
from bitabu.build import build, default_graph


class GraphHtmlTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.repo = demo.create(Path(cls.tmp.name) / "bitabu-demo")
        build(cls.repo, default_graph(cls.repo), importer="builtin")
        cls.out = graph_html.write(cls.repo, default_graph(cls.repo), Path(cls.tmp.name) / "graph.html")
        cls.html = cls.out.read_text(encoding="utf-8")
        payload = re.search(r'<script id="bitabu-data" type="application/json">(.*?)</script>', cls.html, re.S).group(1)
        cls.data = json.loads(payload.replace("<\\/", "</"))

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_offline_single_file(self):
        self.assertNotRegex(self.html, r'<script[^>]+src=')          # nothing loaded from anywhere
        self.assertNotRegex(self.html, r'<link[^>]+href=')
        for marker in ("THREE", "SpriteText", "ForceGraph3D"):
            self.assertIn(marker, self.html)
        self.assertGreater(len(self.html), 1_000_000)                # the three libraries are inside

    def test_the_stale_task_is_red_and_hangs_from_the_open_stage(self):
        tasks = {t["key"]: t for t in self.data["tasks"]}
        self.assertEqual(tasks["checkout/2"]["status"], "stale")
        self.assertEqual(tasks["checkout/2"]["stale_since"], "4575df5")
        self.assertIn("Never round before tax: add tax to the subtotal, then round once.",
                      [e["title"] for e in tasks["checkout/2"]["entries"]])
        self.assertIn("docs/payments.md", tasks["checkout/2"]["stale_docs"])
        self.assertEqual(tasks["checkout/4"]["status"], "closed")
        stages = {s["name"]: s for s in self.data["stages"]}
        self.assertEqual(stages["STAGE_02"]["status"], "open")
        self.assertIn("checkout/2", stages["STAGE_02"]["tasks"])        # left stale by a stage 02 commit
        self.assertIn("checkout/2", stages["STAGE_01"]["tasks"])        # created and ticked in stage 01: two parents

    def test_commits_carry_their_effect(self):
        commits = {c["sha"]: c for c in {s["name"]: s for s in self.data["stages"]}["STAGE_02"]["commits"]}
        self.assertEqual(commits["4575df5"]["effects"], [{"task": "checkout/2", "effect": "stale"}])
        self.assertEqual(commits["44f52d8"]["effects"], [{"task": "checkout/4", "effect": "revisited"}])

    def test_teams_and_owners(self):
        self.assertEqual([t["key"] for t in self.data["teams"]], ["Demo Author @ demo-laptop"])
        self.assertTrue(all(s["owner"] == "Demo Author @ demo-laptop" for s in self.data["stages"]))
        self.assertEqual(self.data["teams"][0]["last"], "2026-11-07T10:00:00+00:00")   # UTC

    def test_the_view_is_read_only(self):
        script = self.html.split('<script id="bitabu-data"', 1)[1]
        for verb in ("fetch(", "XMLHttpRequest", "localStorage", "confirm(", "bitabu log confirm"):
            self.assertNotIn(verb, script)

    def test_collect_needs_no_html(self):
        data = view_data.collect(self.repo, default_graph(self.repo))
        self.assertEqual(data["project"], "bitabu-demo")
        self.assertEqual({k: len(v) for k, v in data["log"].items()}, {"decision": 2, "pitfall": 1, "handover": 0})


if __name__ == "__main__":
    unittest.main()
