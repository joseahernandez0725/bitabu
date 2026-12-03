"""What the commands print: plain characters where the output is not UTF-8, every stale file up to ten."""
from __future__ import annotations

import io
import unittest

from bitabu import cli, queries


def change(n: int) -> dict:
    return {"sha": f"{n:07d}abc", "date": "2026-11-0" + str(1 + n % 9), "subject": f"change {n}"}


class OutputTests(unittest.TestCase):
    def test_plain_forms_when_not_utf8(self):
        raw = io.TextIOWrapper(io.BytesIO(), encoding="cp1252")
        out = cli._Plain(raw)
        out.write("checkout/2 — Card payments … done → ok · 2×")
        out.flush()
        self.assertEqual(raw.buffer.getvalue().decode("ascii"), "checkout/2 - Card payments ... done -> ok - 2x")

    def test_stale_task_lists_up_to_ten_files(self):
        files = [{"file": f"repo/src/f{i}.py", "changes": [change(i)]} for i in range(12)]
        row = {"task": "t/1", "title": "Twelve files", "done_in": change(0), "requirements": [], "files": files}
        text = queries.format_stale_tasks([row])
        self.assertIn("src/f9.py", text)
        self.assertNotIn("src/f10.py", text)
        self.assertIn("… 2 more files", text)


if __name__ == "__main__":
    unittest.main()
