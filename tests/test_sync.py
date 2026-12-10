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


    def start(self, session: str) -> str:
        out = hooks.handle("session-start", {"session_id": session, "cwd": str(self.repo)})
        return out["hookSpecificOutput"]["additionalContext"]

    def tool(self, **args) -> str:
        from bitabu.mcp_server import Server
        return Server(self.repo, Path(self.tmp.name) / "no-graph").call("since_last_sync", args)

    def commit(self, text: str, message: str) -> None:
        write(self.repo, "src/job.py", text)
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-qm", message)

    def test_tool_with_the_session_id_repeats_the_start_summary(self):
        self.commit("A = 2\n", "monday reminder")
        sync.mark(self.repo)                                                # an earlier chat saw "monday reminder"
        self.commit("A = 3\n", "tuesday too")
        start = self.start("s1")
        self.assertIn("call it with session s1 to refresh it", start)
        again = self.tool(session="s1")
        for text in (start, again):
            self.assertIn("Since the last chat on this machine", text)
            self.assertIn("- 1 commits:", text)
            self.assertIn("tuesday too", text)
        self.assertIn("- no new commits", self.tool())                     # without the id: as before

    def test_tool_adds_what_arrived_after_the_start(self):
        sync.mark(self.repo)
        self.start("s1")
        self.commit("A = 2\n", "pulled in the middle of the chat")
        text = self.tool(session="s1")
        self.assertIn("pulled in the middle of the chat", text)
        self.assertIn("pulled in the middle of the chat", self.tool(session="s1"))   # its since is kept

    def test_two_chats_each_their_own_summary(self):
        self.start("a")                                                     # first chat here: recent work
        self.assertIn("- no new commits", self.start("b"))                 # b starts after a moved the mark
        self.assertIn("No earlier chat on this machine; recent work", self.tool(session="a"))
        self.assertIn("- no new commits", self.tool(session="b"))
        self.assertIn("- no new commits", self.tool(session="unknown"))    # an unknown id: as before

    def test_cli_sync_and_peek_as_before(self):
        import io
        from contextlib import redirect_stdout
        from bitabu.cli import main
        sync.mark(self.repo)
        self.commit("A = 2\n", "new work")
        out = io.StringIO()
        with redirect_stdout(out):
            main(["--repo", str(self.repo), "sync", "--peek"])
        self.assertIn("new work", out.getvalue())
        self.assertIn("new work", sync.summary(self.repo))                  # --peek did not move the mark
        with redirect_stdout(io.StringIO()):
            main(["--repo", str(self.repo), "sync"])
        self.assertIn("- no new commits", sync.summary(self.repo))

    def test_cli_sync_with_the_session_id(self):
        import io
        from contextlib import redirect_stdout
        from bitabu.cli import main
        self.commit("A = 2\n", "earlier work")
        sync.mark(self.repo)
        self.commit("A = 3\n", "work before the chat")
        self.start("s1")
        out = io.StringIO()
        with redirect_stdout(out):
            main(["--repo", str(self.repo), "sync", "--peek", "--session", "s1"])   # without MCP, from the shell
        self.assertIn("work before the chat", out.getvalue())

    def test_chats_older_than_a_day_are_forgotten(self):
        import json
        self.start("old")
        path = sync.marker_path(self.repo)
        data = json.loads(path.read_text(encoding="utf-8"))
        data["box"]["chats"]["old"]["at"] -= sync.CHAT_DAYS * 86400 + 60
        path.write_text(json.dumps(data), encoding="utf-8")
        self.start("new")
        self.assertIsNone(sync.chat_since(self.repo, "old"))
        self.assertIsNotNone(sync.chat_since(self.repo, "new"))


if __name__ == "__main__":
    unittest.main()
