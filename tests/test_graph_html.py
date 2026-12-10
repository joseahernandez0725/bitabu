"""`bitabu graph --html` on `bitabu demo`: one offline file whose data says what the view will draw."""
from __future__ import annotations

import json
import re
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from pathlib import Path

from bitabu import demo, graph_html, view_data
from bitabu.build import build, default_graph
from test_build import git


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
        self.assertEqual(self.data["teams"][0]["last"], "2026-11-08T10:00:00+00:00")   # UTC, the last demo commit

    def test_the_view_is_read_only(self):
        script = self.html.split('<script id="bitabu-data"', 1)[1]
        for verb in ("XMLHttpRequest", "localStorage", "confirm(", "bitabu log confirm", "method:", "POST"):
            self.assertNotIn(verb, script)
        # the only request the page makes is reading data.json, and only when served live
        self.assertEqual(re.findall(r"fetch\('([^'?]+)", script), ["data.json"])
        self.assertIn("const LIVE = false;", script)

    def test_collect_needs_no_html(self):
        data = view_data.collect(self.repo, default_graph(self.repo))
        self.assertEqual(data["project"], "bitabu-demo")
        self.assertEqual({k: len(v) for k, v in data["log"].items()}, {"decision": 2, "pitfall": 1, "handover": 0})


class ServeTests(unittest.TestCase):
    """`bitabu graph --serve`: the page and data.json on localhost; the board live, the graph rebuilt only on a new HEAD."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.repo = demo.create(Path(cls.tmp.name) / "bitabu-demo")
        cls.graph = default_graph(cls.repo)
        build(cls.repo, cls.graph, importer="builtin")
        cls.rebuilds = []
        cls.live = graph_html.LiveData(cls.repo, cls.graph,
                                       rebuild=lambda r, g: (cls.rebuilds.append(1), build(r, g, importer="builtin")))
        cls.server = graph_html.make_server(cls.live, 0)            # port 0: any free port
        cls.port = cls.server.server_address[1]
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.tmp.cleanup()

    def get(self, path: str) -> bytes:
        with urllib.request.urlopen(f"http://127.0.0.1:{self.port}{path}", timeout=60) as r:
            self.assertEqual(r.headers["Cache-Control"], "no-store")
            return r.read()

    def test_page_and_data(self):
        page = self.get("/").decode("utf-8")
        self.assertIn("const LIVE = true;", page)
        data = json.loads(self.get("/data.json?t=1"))
        self.assertEqual({t["key"]: t["status"] for t in data["tasks"]}["checkout/2"], "stale")

    def test_a_claim_shows_up_without_a_rebuild_and_a_commit_triggers_one(self):
        from bitabu import coord
        before = len(self.rebuilds)
        coord.start(self.repo, "chat-live-1", str(self.repo))
        coord.claim(self.repo, "chat-live-1", "Receipts", ["src/payments.py"])
        task = {t["key"]: t for t in json.loads(self.get("/data.json"))["tasks"]}["checkout/2"]
        self.assertEqual((task["claim_task"], bool(task["claim_last"])), ("Receipts", True))
        self.assertEqual(len(self.rebuilds), before)                  # the board is read live, no rebuild
        (self.repo / "src" / "report.py").write_text("def daily(p, r):\n    return 0\n", encoding="utf-8")
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-qm", "report: a first daily total")
        json.loads(self.get("/data.json"))
        self.assertEqual(len(self.rebuilds), before + 1)              # HEAD moved: rebuilt once
        json.loads(self.get("/data.json"))
        self.assertEqual(len(self.rebuilds), before + 1)              # and not again while HEAD stays

    def test_unknown_paths_are_404(self):
        with self.assertRaises(urllib.error.HTTPError) as ctx:
            self.get("/secrets")
        self.assertEqual(ctx.exception.code, 404)


if __name__ == "__main__":
    unittest.main()
