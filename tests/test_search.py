"""`bitabu log search` / search_log: the log in a Relate full-text index, searched with Cypher's SEARCH, on the demo."""
from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from bitabu import demo, queries
from bitabu.build import build, default_graph
from bitabu.mcp_server import Server
from bitabu.relate_client import Relate


class SearchLogTests(unittest.TestCase):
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

    def ids(self, text: str, type_: str = "") -> list[str]:
        return [r["id"] for r in queries.search_log(self.db, text, type_)]

    def test_a_singular_word_finds_the_decision_first(self):
        found = self.ids("refund")                                   # the entry says "Refunds": plurals are joined
        self.assertEqual(found[0], "2026-11-05-demo-laptop-refunds-original-payment")
        self.assertIn("2026-11-04-demo-laptop-stage-02-refunds-receipts", found)     # the stage comes after

    def test_type_filter(self):
        self.assertEqual(self.ids("cents"), ["2026-11-02-demo-laptop-amounts-in-cents",
                                             "2026-11-10-sam-desktop-receipts-format-cents"])
        self.assertEqual(self.ids("cents", "pitfall"), ["2026-11-10-sam-desktop-receipts-format-cents"])

    def test_no_match_and_signs(self):
        self.assertEqual(self.ids("zzzqqq"), [])
        self.assertIn('No log entry matches "zzzqqq"', queries.format_search([], queries.search_words("zzzqqq")))
        self.assertEqual(self.ids("+cents!"), self.ids("cents"))           # the full-text query rejects + and !
        self.assertEqual(self.ids("the of"), [])                             # only stop words: nothing to search

    def test_a_replaced_entry_is_marked(self):
        rows = queries.search_log(self.db, "cart payments", "stage")
        opened = next(r for r in rows if r["id"] == "2026-11-02-demo-laptop-stage-01-cart-payments")
        self.assertEqual(opened["superseded_by"], "2026-11-04-demo-laptop-stage-01-closed")
        self.assertIn("superseded by 2026-11-04-demo-laptop-stage-01-closed",
                      queries.format_search(rows, queries.search_words("cart payments")))

    def test_over_mcp(self):
        reply = Server(self.repo, default_graph(self.repo)).handle(
            {"jsonrpc": "2.0", "id": 1, "method": "tools/call",
             "params": {"name": "search_log", "arguments": {"words": "refund"}}})
        text = reply["result"]["content"][0]["text"]
        self.assertTrue(text.startswith('2 log entries match "refund"'), text)
        self.assertIn("Refunds go back to the original payment", text)


if __name__ == "__main__":
    unittest.main()
