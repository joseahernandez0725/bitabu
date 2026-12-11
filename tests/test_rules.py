"""The team's rules in .bitabu-rules/: Cypher that should return nothing, run read-only, warned of in verify."""
from __future__ import annotations

import shutil
import tempfile
import unittest
from pathlib import Path

from bitabu import brief, rules
from bitabu.build import build
from bitabu.relate_client import Relate
from test_build import git, write

REQS = ("# Requirements\n\n### Requirement 1: Shop\n\n#### Acceptance Criteria\n\n"
        "1. THE shop SHALL sell.\n2. THE shop SHALL refund.\n")
TASKS = "# Tasks\n\n- [ ] 1. Sell in `src/a.py`\n  - _Requirements: 1.1_\n"
UNCOVERED = ("// rule: every acceptance criterion has a task\n"
             "// why: a criterion no task covers is never checked\n"
             "MATCH (r:Requirement {level: 2}) WHERE NOT EXISTS { MATCH (:Task)-[:COVERS]->(r) }\n"
             "RETURN r.key AS item\n")


class RulesTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.repo = Path(cls.tmp.name) / "rules-repo"
        cls.repo.mkdir()
        git(cls.repo, "init", "-q", "-b", "main")
        write(cls.repo, "specs/shop/requirements.md", REQS)
        write(cls.repo, "specs/shop/tasks.md", TASKS)
        write(cls.repo, "src/a.py", "A = 1\n")
        git(cls.repo, "add", "-A")
        git(cls.repo, "commit", "-qm", "start")
        cls.graph = Path(cls.tmp.name) / "graph"
        build(cls.repo, cls.graph, importer="builtin")

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def tearDown(self):
        shutil.rmtree(self.repo / rules.RULES_DIR, ignore_errors=True)

    def rule(self, name: str, text: str) -> None:
        write(self.repo, f"{rules.RULES_DIR}/{name}.cypher", text)

    def results(self) -> list[rules.Result]:
        with Relate(self.graph, read_only=True) as db:
            return rules.run(db, rules.load(self.repo))

    def test_a_broken_rule_comes_with_its_reason_and_rows(self):
        self.rule("uncovered", UNCOVERED)
        [r] = self.results()
        self.assertEqual((r.rule.name, r.rule.why), ("every acceptance criterion has a task",
                                                     "a criterion no task covers is never checked"))
        self.assertEqual(r.items, ["shop/1.2"])
        text = rules.format_rules([r])
        self.assertIn("1 rule in .bitabu-rules/, 1 broken", text)
        self.assertIn("  shop/1.2", text)

    def test_a_rule_with_an_error_is_reported_and_the_others_run(self):
        self.rule("a-bad", "// rule: broken syntax\nMATCH (n RETURN n\n")
        self.rule("b-good", UNCOVERED)
        bad, good = self.results()
        self.assertTrue(bad.error)
        self.assertEqual(good.items, ["shop/1.2"])
        self.assertIn("broken syntax (.bitabu-rules/a-bad.cypher): could not run", rules.format_rules([bad, good]))

    def test_a_rule_cannot_write(self):
        with Relate(self.graph, read_only=True) as db:
            before = db.read("MATCH (n) RETURN count(n) AS n")[0]["n"]
        self.rule("writes", "// rule: tries to write\nCREATE (x:Intruder {name: 'x'}) RETURN x.name AS item\n")
        [r] = self.results()
        self.assertTrue(r.error)
        with Relate(self.graph, read_only=True) as db:
            self.assertEqual(db.read("MATCH (n) RETURN count(n) AS n")[0]["n"], before)

    def test_no_rules(self):
        self.assertEqual(rules.format_rules(self.results()), "No rules in .bitabu-rules/.")
        self.assertEqual(brief.rule_checks(self.repo, self.graph), [])

    def test_verify_warns_and_still_passes(self):
        self.rule("uncovered", UNCOVERED)
        checks = brief.verify(self.repo, self.graph, [], [], run=lambda repo, c: brief.Check("ok", "passed"))
        texts = [c.text for c in checks if c.state == "check"]
        self.assertIn("rule broken: every acceptance criterion has a task: shop/1.2", texts)
        self.assertTrue(all(c.state != "failed" for c in checks))


if __name__ == "__main__":
    unittest.main()
