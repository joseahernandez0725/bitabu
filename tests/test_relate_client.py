"""The Relate client returns whole answers, or says that it could not."""
from __future__ import annotations

import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from bitabu.relate_client import Relate, RelateError


class WholeAnswersTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.store = Path(tmp.name) / "graph"

    def test_a_long_answer_arrives_whole(self):
        # over both limits of Relate 1.7.0 (100 rows, 64 KiB), also where the person's shell sets one
        with mock.patch.dict(os.environ, {"RELATE_MAX_ROWS": "10"}), Relate(self.store) as db:
            rows = db.read("UNWIND range(1, 3000) AS i RETURN i, $text AS text", text="x" * 100)
        self.assertEqual([r["i"] for r in rows], list(range(1, 3001)))

    def test_a_cut_answer_is_an_error(self):
        cut = {"rows": [{"n": 1}], "truncated": True, "rowCap": {"kept": 1, "total": 2}, "error": None}
        with Relate(self.store) as db:
            with mock.patch.object(db, "_request", return_value={"content": [{"text": json.dumps(cut)}]}):
                with self.assertRaisesRegex(RelateError, "only the first 1 rows"):
                    db.read("MATCH (n) RETURN n")


if __name__ == "__main__":
    unittest.main()
