"""A file only one person changed in the window (180 days before the newest commit): context_for, the brief and the
pull request comment say so, and only when two people or more worked in that window."""
from __future__ import annotations

import os
import subprocess
import tempfile
import unittest
from pathlib import Path

from bitabu import brief, demo, queries
from bitabu.build import build, default_graph
from bitabu.relate_client import Relate
from test_build import write


def commit(repo: Path, who: str, date: str, message: str) -> None:
    env = {**os.environ, "GIT_AUTHOR_DATE": date, "GIT_COMMITTER_DATE": date}
    for args in (["add", "-A"], ["commit", "-qm", message]):
        subprocess.run(["git", "-c", f"user.name={who}", "-c", f"user.email={who.lower()}@example.invalid",
                        "-c", "core.autocrlf=false", "-C", str(repo), *args], check=True, env=env,
                       capture_output=True)


class SoleKnowerTests(unittest.TestCase):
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

    def test_the_demo(self):
        payments = queries.context_for(self.db, self.repo.name, "src/payments.py")
        self.assertEqual(payments["sole_knower"]["name"], "Demo Author")
        self.assertIn("- Only Demo Author changed it in the last 180 days of the history", queries.format_context(payments))
        self.assertIsNone(queries.context_for(self.db, self.repo.name, "src/receipts.py")["sole_knower"])  # two people
        b = brief.make(self.repo, default_graph(self.repo), "checkout/2")
        self.assertEqual(b.sole, [("src/payments.py", "Demo Author")])
        self.assertIn("  known by one person: src/payments.py (Demo Author)", brief.format_brief(b))

    def build_repo(self, name: str, commits: list[tuple[str, str, str]]) -> Path:
        repo = Path(self.tmp.name) / name
        repo.mkdir()
        subprocess.run(["git", "init", "-q", "-b", "main", str(repo)], check=True)
        for i, (who, date, file) in enumerate(commits):
            write(repo, file, f"V = {i}\n")
            commit(repo, who, date, f"change {i}")
        build(repo, Path(self.tmp.name) / f"graph-{name}", importer="builtin")
        return repo

    def test_one_person_in_the_repository_says_nothing(self):
        repo = self.build_repo("alone", [("Ana", "2026-05-01T10:00:00+00:00", "src/x.py"),
                                         ("Ana", "2026-06-01T10:00:00+00:00", "src/x.py")])
        with Relate(Path(self.tmp.name) / "graph-alone", read_only=True) as db:
            self.assertIsNone(queries.context_for(db, repo.name, "src/x.py")["sole_knower"])

    def test_a_commit_before_the_window_does_not_count(self):
        repo = self.build_repo("window", [("Ben", "2025-01-01T10:00:00+00:00", "src/x.py"),    # long before
                                          ("Ana", "2026-05-01T10:00:00+00:00", "src/x.py"),
                                          ("Ben", "2026-06-01T10:00:00+00:00", "src/y.py")])
        with Relate(Path(self.tmp.name) / "graph-window", read_only=True) as db:
            self.assertEqual(queries.context_for(db, repo.name, "src/x.py")["sole_knower"]["name"], "Ana")


if __name__ == "__main__":
    unittest.main()
