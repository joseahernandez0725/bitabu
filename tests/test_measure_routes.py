"""scripts/measure_routes.py: a task's words are taken as if it named no file, so a file is never found by its name."""
from __future__ import annotations

import importlib.util
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("measure_routes", ROOT / "scripts" / "measure_routes.py")
measure_routes = importlib.util.module_from_spec(spec)
spec.loader.exec_module(measure_routes)


class MeasureRoutesTests(unittest.TestCase):
    def test_no_file_name_is_left_in_the_words(self):
        words = measure_routes.words_without_files(
            "Validate steps in `packages/compiler/src/validator.js`",
            "- [x] 3. Validate steps in packages/compiler/src/validator.js and check.ts\n"
            "  - _Requirements: 2.1, 2.3_; verify: `npm test`")
        self.assertIn("validate", words)
        self.assertNotIn("validator", words)                     # only inside a path: removed with it
        self.assertFalse([w for w in words if w in ("js", "ts", "packages", "compiler", "requirements", "npm")])

    def test_code_routes_only(self):
        self.assertTrue(measure_routes.code("src/a.py"))
        self.assertFalse(measure_routes.code("docs/a.md"))


if __name__ == "__main__":
    unittest.main()
