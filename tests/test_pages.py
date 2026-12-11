"""The Cypher page of Pages: its queries are the README's, and the saved demo store exports whole."""
from __future__ import annotations

import importlib.util
import json
import re
import unittest
from pathlib import Path

from test_readme_queries import QUERY, README, section

ROOT = Path(__file__).resolve().parents[1]


class PagesTests(unittest.TestCase):
    def test_the_page_asks_the_readme_queries(self):
        text = section(README.read_text(encoding="utf-8"))
        readme = [q for q, _ in QUERY.findall(text)]
        titles = re.findall(r'\*\*\d\. "(.*?)"\*\*', text)
        page = json.loads((ROOT / "pages" / "queries.json").read_text(encoding="utf-8"))
        self.assertEqual([q["cypher"] for q in page], readme)                # README and page never drift apart
        self.assertEqual([q["title"] for q in page], titles)

    def test_the_saved_store_exports_whole(self):
        spec = importlib.util.spec_from_file_location("export_graph_json", ROOT / "scripts" / "export_graph_json.py")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        data = mod.export(ROOT / "examples" / "demo-graph")
        self.assertEqual((len(data["nodes"]), len(data["relationships"])), (65, 297))
        commit = next(n for n in data["nodes"] if "Commit" in n["labels"])
        self.assertRegex(commit["p"]["authored_at"], r"^\d{4}-\d\d-\d\dT")    # a date, turned back by the page

    def test_the_page_loads_nothing_from_elsewhere(self):
        html = (ROOT / "pages" / "cypher.html").read_text(encoding="utf-8")
        self.assertNotRegex(html, r"<script[^>]*src=")
        self.assertNotRegex(html, r'(import|fetch)\s*\(?\s*["\']https?:')


if __name__ == "__main__":
    unittest.main()
