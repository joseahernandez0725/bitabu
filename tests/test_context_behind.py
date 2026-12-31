"""context_for when the graph is older than the repository: git and the log fill in, and it says so."""
from __future__ import annotations

import unittest

from bitabu import brief, queries
from bitabu.mcp_server import Server
from test_build import GraphCase, git, write
from test_worklog import M, entry


class BehindTests(GraphCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        write(cls.repo, "src/reminder.py", "def send():\n    return 'friday'\n")
        write(cls.repo, "src/late.py", "LATE = 1\n")
        write(cls.repo, *entry("pitfall", "late", "confirmed", "STAGE_01", ["src/late.py"], body="Never before noon."))
        git(cls.repo, "add", "-A")
        git(cls.repo, "commit", "-qm", "merged after the build")

    def text(self, path: str) -> str:
        return queries.format_context(brief.context(self.db, self.repo, path))

    def test_a_file_the_graph_does_not_know(self):
        text = Server(self.repo, self.graph).call("context_for", {"path": "src/late.py"})
        self.assertIn("Not in the graph yet: this comes from git and the log", text)
        self.assertIn('"merged after the build"', text)
        self.assertIn(f"- Never before noon. [{M}-late]", text)

    def test_a_known_file_with_a_newer_commit(self):
        text = self.text("src/reminder.py")
        self.assertIn("Commits on it that the graph does not have yet", text)
        self.assertIn("reminders/1.1 [done]", text)                    # and what the graph knows

    def test_nothing_to_add(self):
        self.assertNotIn("does not have yet", self.text("src/quiet.py"))
        self.assertIn("src/none.py: not in the graph (new file", self.text("src/none.py"))


if __name__ == "__main__":
    unittest.main()
