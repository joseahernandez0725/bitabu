"""since_last_sync: a short summary of what changed since the last chat on this machine."""
from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path

from bitabu import hooks, sync, writer
from test_build import git, write
from test_worklog import entry


class SyncTests(unittest.TestCase):
    def setUp(self):
        os.environ["BITABU_MACHINE"] = "box"
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = Path(self.tmp.name) / "y-repo"
        self.repo.mkdir()
        git(self.repo, "init", "-q", "-b", "main")
        write(self.repo, "src/job.py", "A = 1\n")
        write(self.repo, *entry("stage", "stage-01", "open", "STAGE_01"))
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-qm", "start")

    def tearDown(self):
        os.environ.pop("BITABU_MACHINE", None)
        self.tmp.cleanup()

    def test_first_time_then_only_what_is_new(self):
        first = sync.summary(self.repo, Path(self.tmp.name) / "no-graph")
        self.assertIn("No earlier chat on this machine", first)
        self.assertIn("no graph yet: run `bitabu build`", first)
        sync.mark(self.repo)
        self.assertIn("- no new commits", sync.summary(self.repo))

        write(self.repo, "src/job.py", "A = 2\n")
        w = writer.propose(self.repo, "decision", "Send on Monday", why="Clients read mail then.",
                           affects=["src/job.py"], today="2026-11-20")
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-qm", "monday reminder")
        text = sync.summary(self.repo)
        self.assertIn("Since the last chat on this machine", text)
        self.assertIn("- 1 commits:", text)
        self.assertIn("monday reminder", text)
        self.assertIn("Send on Monday [proposed]", text)
        self.assertIn("- open stage: STAGE_01", text)
        self.assertIn(f"waiting for the person's approval: 1 ({w.id})", text)
        self.assertNotIn("start", text.split("commits:")[1].split("- new")[0])  # older work is not repeated

    def test_session_start_hook_brings_the_summary_and_moves_the_mark(self):
        out = hooks.handle("session-start", {"session_id": "s1", "cwd": str(self.repo)})
        context = out["hookSpecificOutput"]["additionalContext"]
        self.assertIn("this chat is session s1", context)
        self.assertIn("recent work", context)
        self.assertTrue(sync.last_seen(self.repo))
        second = hooks.handle("session-start", {"session_id": "s2", "cwd": str(self.repo)})
        self.assertIn("- no new commits", second["hookSpecificOutput"]["additionalContext"])


if __name__ == "__main__":
    unittest.main()
