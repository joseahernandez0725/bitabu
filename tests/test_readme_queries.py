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

    def test_four_queries_with_their_output(self):
        self.assertEqual(len(self.pairs), 4)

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

    def test_schema_diagram_matches_the_graph(self):
        """docs/img/schema.svg draws every relationship type and label the demo's graph has, and nothing else
        (RENAMED_TO and Change exist in the schema but not in the demo, which renames nothing)."""
        svg = (README.parent / "docs" / "img" / "schema.svg").read_text(encoding="utf-8")
        edge_labels = " ".join(re.findall(r'font-size="12"[^>]*>([^<]+)</text>', svg))
        words = set(re.findall(r"\b[A-Z][A-Z_]{2,}\b", edge_labels))
        types = {r["t"] for r in self.db.read("MATCH ()-[r]->() RETURN DISTINCT type(r) AS t")}
        self.assertEqual(words, types | {"RENAMED_TO"})
        labels = {lab for r in self.db.read("MATCH (n) RETURN DISTINCT labels(n) AS l") for lab in r["l"]}
        drawn = set(re.findall(r"\b[A-Z][a-z]+\b", " ".join(re.findall(r">([^<]+)</text>", svg))))
        self.assertLessEqual(labels, drawn)

    def test_saved_graph_is_the_demo_graph(self):
        """examples/demo-graph/ (written by scripts/save_demo_graph.py) opens read-only as it is in git, holds the
        same nodes, relationships and properties as a fresh build of the demo, and answers the README's queries."""
        saved_dir = README.parent / "examples" / "demo-graph"
        before = {p: p.read_bytes() for p in saved_dir.rglob("*") if p.is_file()}
        saved = Relate(saved_dir, read_only=True)
        try:
            for statement in ("MATCH (n) RETURN labels(n) AS l, properties(n) AS p",
                              "MATCH (a)-[r]->(b) RETURN type(r) AS t, properties(r) AS p, "
                              "properties(a) AS a, properties(b) AS b"):
                with self.subTest(statement[:30]):
                    rows = lambda db: sorted(json.dumps(r, sort_keys=True) for r in db.read(statement))
                    self.assertEqual(rows(saved), rows(self.db),
                                     "the demo changed: run python scripts/save_demo_graph.py")
            for statement, _ in self.pairs:
                self.assertEqual(sorted(json.dumps(normalized(r), sort_keys=True) for r in saved.read(statement)),
                                 sorted(json.dumps(normalized(r), sort_keys=True) for r in self.db.read(statement)))
        finally:
            saved.close()
        after = {p: p.read_bytes() for p in saved_dir.rglob("*") if p.is_file()}
        self.assertEqual(after, before, "opening the saved graph read-only changed its files")

    def test_without_revisited_task_4_is_a_false_alarm(self):
        """The README's claim about query 1: dropping the REVISITED condition adds checkout/4."""
        first = self.pairs[0][0]
        without = re.sub(r"\n\s*AND NOT EXISTS \{.*?\}", "", first, flags=re.S)
        tasks = sorted({row["task"] for row in self.db.read(without)})
        self.assertEqual(tasks, ["checkout/2", "checkout/4"])


if __name__ == "__main__":
    unittest.main()
