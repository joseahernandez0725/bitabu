"""What counts as a change to the code (noise.py): comments, spacing and reflow do not."""
from __future__ import annotations

import subprocess
import tempfile
import unittest
from pathlib import Path

from bitabu.noise import code_lines, noise


def changed(old: str, new: str, path: str) -> tuple[list[int], list[int]]:
    """Lines git shows as changed that are not noise."""
    import re
    with tempfile.TemporaryDirectory() as tmp:
        a, b = Path(tmp) / "a", Path(tmp) / "b"
        a.write_text(old, encoding="utf-8", newline="\n")
        b.write_text(new, encoding="utf-8", newline="\n")
        diff = subprocess.run(["git", "diff", "--no-index", "-U0", "-w", str(a), str(b)], capture_output=True,
                              text=True, encoding="utf-8").stdout
    was, now = set(), set()
    for h in re.finditer(r"^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@", diff, re.M):
        i, n, j, m = (int(x) if x is not None else 1 for x in h.groups())
        was |= set(range(i, i + n))
        now |= set(range(j, j + m))
    x, y = noise(old, new, diff, path)
    return sorted(was - x), sorted(now - y)


class NoiseTests(unittest.TestCase):
    def test_noise(self):
        for name, old, new, path in (
            ("comment reworded", "a = 1  # one\n", "a = 1  # uno\n", "x.py"),
            ("comment added", "a = 1\n", "# why\na = 1\n", "x.py"),
            ("block comment", "a();\n", "/* one\n   two\n*/\na();\n", "x.ts"),
            ("statement split", "f(a, b)\n", "f(\n    a,\n    b)\n", "x.py"),
            ("blank line", "a = 1\nb = 2\n", "a = 1\n\nb = 2\n", "x.py"),
        ):
            with self.subTest(name):
                self.assertEqual(changed(old, new, path), ([], []))

    def test_code(self):
        for name, old, new, path in (
            ("a value", "a = 1  # one\n", "a = 2  # one\n", "x.py"),
            ("a # in a string", "a = 'x # one'\n", "a = 'x # two'\n", "x.py"),
            ("a // in a string", "u = 'http://one'\n", "u = 'http://two'\n", "x.js"),
            ("a // in a regular expression", "r = /a\\//.test(one)\n", "r = /a\\//.test(two)\n", "x.js"),
            ("a string over lines", "s = \"\"\"\n# one\n\"\"\"\n", "s = \"\"\"\n# two\n\"\"\"\n", "x.py"),
            ("a shell expansion", "echo ${x#one}\n", "echo ${x#two}\n", "x.sh"),
            ("a comment turned into code", "# a = 1\n", "a = 1\n", "x.py"),
            ("an unknown extension", "# one\n", "# two\n", "x.unknown"),
        ):
            with self.subTest(name):
                self.assertNotEqual(changed(old, new, path), ([], []))

    def test_only_the_real_line_of_a_mixed_change(self):
        old = "a = 1  # one\nb = 2\nc = 3\n"
        self.assertEqual(changed(old, "a = 1  # uno\nb = 9\nc = 3\n", "x.py"), ([2], [2]))

    def test_a_line_after_a_block_comment_is_code(self):
        self.assertEqual(code_lines("/* a\nb */ c = 1;", "x.c"), [(), ("c", "=", "1", ";")])


if __name__ == "__main__":
    unittest.main()
