"""The Cypher page of Pages: its queries are the README's, and the saved demo store exports whole."""
from __future__ import annotations

import importlib.util
import json
import re
import shutil
import subprocess
import unittest
from pathlib import Path

from bitabu import specs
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

    def test_the_try_page_asks_only_github(self):
        html = (ROOT / "pages" / "try.html").read_text(encoding="utf-8")
        self.assertNotRegex(html, r"<script[^>]*src=")
        self.assertNotIn("innerHTML", html)                       # names and subjects come from other people's repositories
        self.assertEqual(set(re.findall(r'fetch\([`"](https?://[^/$]+)', html)),
                         {"https://api.github.com", "https://raw.githubusercontent.com"})

    @unittest.skipUnless(shutil.which("node"), "needs node")
    def test_the_try_page_reads_tasks_as_bitabu_does(self):
        old = "- [ ] 1. Job in `src/a.py`\n  - [ ] 1.1 Part `src/a.py`\n- [ ] 2. Other `gone.py`\n"
        new = "- [x] 1. Job in `src/a.py`\n  - [x] 1.1 Part `src/a.py`\n- [ ] 2. Other `gone.py`\n# End\nnot a task\n"
        code = (f"import {{ parseTasks, history, paths }} from {json.dumps((ROOT / 'pages/try.js').as_uri())};"
                f"const v = {json.dumps([['c1', old], ['c2', new], ['c3', new]])}.map(([sha, t]) => ({{sha, tasks: parseTasks(t)}}));"
                "console.log(JSON.stringify({h: history(v), p: paths('`src/a.py:3` `gone.py` `--flag x` `word`')}));")
        out = json.loads(subprocess.run(["node", "--input-type=module", "-e", code], capture_output=True, text=True,
                                        encoding="utf-8", check=True).stdout)
        self.assertEqual([(t["number"], t["done"], t["revisited"]) for t in out["h"]],
                         [("1.1", "c2", ["c1", "c2"]), ("2", "", ["c1"])])
        self.assertEqual(out["p"], ["src/a.py", "gone.py"])
        for text in (old, new):
            self.assertEqual(list(specs.parse_tasks(text)), ["1", "1.1", "2"])


if __name__ == "__main__":
    unittest.main()
