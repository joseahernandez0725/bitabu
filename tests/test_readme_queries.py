"""The Cypher in the README's "Why a graph" section runs on `bitabu demo` and prints what the README shows."""
from __future__ import annotations

import json
import re
import tempfile
import unittest
from pathlib import Path

from bitabu import demo
from bitabu.build import build, default_graph
from bitabu.relate_client import Relate

README = Path(__file__).resolve().parents[1] / "README.md"
QUERY = re.compile(r'```sh\nbitabu query "(.*?)"\n```\s*```text\n(.*?)\n```', re.S)


def section(text: str) -> str:
    start = text.index("## Why a graph")
    end = text.index("\n## ", start + 1)
    return text[start:end]


def normalized(row: dict) -> dict:
    return {k: sorted(v) if isinstance(v, list) else v for k, v in row.items()}


class ReadmeQueryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        repo = demo.create(Path(cls.tmp.name) / "bitabu-demo")
        build(repo, default_graph(repo), importer="builtin")
        cls.db = Relate(default_graph(repo), read_only=True)
        cls.pairs = QUERY.findall(section(README.read_text(encoding="utf-8")))

    @classmethod
    def tearDownClass(cls):
        cls.db.close()
        cls.tmp.cleanup()

    def test_three_queries_with_their_output(self):
        self.assertEqual(len(self.pairs), 3)

    def test_each_query_prints_what_the_readme_shows(self):
        for statement, shown in self.pairs:
            with self.subTest(statement[:60]):
                expected = [normalized(json.loads(line)) for line in shown.splitlines() if line.strip()]
                got = [normalized(row) for row in self.db.read(statement)]
                self.assertEqual(sorted(got, key=json.dumps), sorted(expected, key=json.dumps))

    def test_try_it_prints_what_the_readme_shows(self):
        """Try it: `bitabu stale` in the demo prints the README's block, byte for byte, on every OS (the commit ids
        are fixed; line endings are normalised so a Windows checkout compares the same)."""
        from bitabu import queries
        text = README.read_text(encoding="utf-8").replace("\r\n", "\n")
        shown = re.search(r"What `bitabu stale` answers there.*?```text\n(.*?)\n```", text, re.S).group(1)
        self.assertEqual(queries.format_stale_tasks(queries.stale_tasks(self.db)), shown)

    def test_without_revisited_task_4_is_a_false_alarm(self):
        """The README's claim about query 1: dropping the REVISITED condition adds checkout/4."""
        first = self.pairs[0][0]
        without = re.sub(r"\n\s*AND NOT EXISTS \{.*?\}", "", first, flags=re.S)
        tasks = sorted({row["task"] for row in self.db.read(without)})
        self.assertEqual(tasks, ["checkout/2", "checkout/4"])


if __name__ == "__main__":
    unittest.main()
