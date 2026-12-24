"""A task's brief (claim by spec task key) and `bitabu verify`, on the invented repo of test_build."""
from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from bitabu import brief, coord, hooks, writer
from test_build import GraphCase, git, write

A, B = "aaaa1111-session-a", "bbbb2222-session-b"


def py(code: str) -> str:
    return f'"{sys.executable}" -c "{code}"'


class BriefTests(GraphCase):
    def tearDown(self):
        git(self.repo, "checkout", "-q", "--", ".")
        subprocess.run(["git", "-C", str(self.repo), "clean", "-qfd"], check=True)
        coord.store_path(self.repo).unlink(missing_ok=True)

    def hook(self, event: str, session: str, file: str = "") -> dict | None:
        payload = {"session_id": session, "cwd": str(self.repo), "hook_event_name": event}
        if file:
            payload["tool_input"] = {"file_path": str(self.repo / file)}
        return hooks.handle(event, payload)

    def test_brief_of_a_task(self):
        b = brief.make(self.repo, self.graph, "reminders/1.1")
        self.assertEqual(b.title, "Send on Monday in `src/reminder.py`")
        self.assertTrue(b.done)
        self.assertEqual(b.routes, ["src/reminder.py"])
        self.assertEqual([k for k, _ in b.requirements], ["reminders/1.1", "reminders/1.2"])
        self.assertIn("name the open period and nothing else", dict(b.requirements)["reminders/1.2"])
        self.assertEqual(b.verify, "")
        open_task = brief.make(self.repo, self.graph, "reminders/1.2")    # names no file
        self.assertFalse(open_task.done)
        self.assertEqual(open_task.routes, [])
        with self.assertRaises(writer.LogError):
            brief.make(self.repo, self.graph, "reminders/9")

    def test_verify_command_of_the_repo_and_of_the_task(self):
        write(self.repo, brief.VERIFY_FILE, "# how to check this repository\npython -m unittest\n")
        self.assertEqual(brief.make(self.repo, self.graph, "reminders/1.1").verify, "python -m unittest")
        tasks = (self.repo / "specs/reminders/tasks.md").read_text(encoding="utf-8")
        write(self.repo, "specs/reminders/tasks.md",
              tasks.replace("- _Requirements: 1.1 to 1.2_", "- _Requirements: 1.1 to 1.2_; verify: `pytest tests/test_x.py`"))
        b = brief.make(self.repo, self.graph, "reminders/1.1")
        self.assertEqual((b.verify, b.verify_from), ("pytest tests/test_x.py", "the task"))
        self.assertEqual(b.routes, ["src/reminder.py"])                     # the command's path is no route

    def test_a_task_that_names_what_does_not_exist_yet(self):
        path = "specs/reminders/tasks.md"
        tasks = (self.repo / path).read_text(encoding="utf-8")
        write(self.repo, path, tasks.replace("1.2 Quiet hours", "1.2 Quiet hours in `core/`"))
        self.assertIn(f"{A} takes reminders/1.2 and holds core/\n",
                      brief.take(self.repo, self.graph, A, "reminders/1.2", []))
        self.assertIsNone(self.hook("pre-edit", A, "core/hours.py"))
        write(self.repo, "core/hours.py", "NIGHT = 22\n")
        checks = brief.verify(self.repo, self.graph, ["reminders/1.2"], ["core/"])
        self.assertTrue(any("reminders/1.2 is still unticked" in c.text for c in checks))
        write(self.repo, path, tasks.replace("1.2 Quiet hours", "1.2 Quiet hours in `core/` and `core/new.py`"))
        self.assertEqual(brief.make(self.repo, self.graph, "reminders/1.2").routes, ["core/new.py"])  # a file wins

    def test_take_a_task_and_edit_outside_it(self):
        text = brief.take(self.repo, self.graph, A, "reminders/1.1", [])
        self.assertIn(f"{A} takes reminders/1.1 and holds src/reminder.py", text)
        self.assertIn("reminders/1.2: THE reminder SHALL name the open period", text)
        self.assertIn("no verification command", text)
        board = coord.format_board(coord.board(self.repo))
        self.assertIn("reminders/1.1 — Send on Monday in `src/reminder.py`: src/reminder.py", board)
        self.assertIsNone(self.hook("pre-edit", A, "src/reminder.py"))      # its route
        self.assertIsNone(self.hook("pre-edit", A, "specs/reminders/tasks.md"))   # ticking its own task
        stop = self.hook("pre-edit", A, "src/quiet.py")                     # outside: stopped once, told why
        self.assertEqual(stop["hookSpecificOutput"]["permissionDecision"], "deny")
        self.assertIn("src/quiet.py is not in the routes of reminders/1.1",
                      stop["hookSpecificOutput"]["permissionDecisionReason"])
        again = self.hook("pre-edit", A, "src/quiet.py")
        self.assertNotIn("hookSpecificOutput", again)
        self.assertIn("edited after the warning", again["systemMessage"])
        self.hook("post-edit", A, "src/quiet.py")                           # now it holds it too
        self.assertIsNone(self.hook("pre-edit", A, "src/quiet.py"))
        self.assertIsNone(self.hook("pre-edit", B, "docs/guide.md"))        # took no task: no routes to keep
        conflict = self.hook("pre-edit", B, "src/reminder.py")              # another chat's route
        self.assertIn("held by chat aaaa1111", conflict["hookSpecificOutput"]["permissionDecisionReason"])
        text = brief.take(self.repo, self.graph, B, "reminders/1.1", ["tests/test_reminder.py"])
        self.assertIn("holds src/reminder.py, tests/test_reminder.py", text)
        self.assertIn("WARNING: src/reminder.py is held by chat aaaa1111", text)

    def test_take_by_name_needs_files(self):
        self.assertIn("holds src/quiet.py for: quiet hours", brief.take(self.repo, self.graph, A, "quiet hours",
                                                                          ["src/quiet.py"]))
        with self.assertRaises(writer.LogError):
            brief.take(self.repo, self.graph, A, "quiet hours", [])
        with self.assertRaises(writer.LogError):                           # looks like a key, is no task
            brief.take(self.repo, self.graph, A, "reminders/9", [])
        self.assertIn("taken as a name", brief.take(self.repo, self.graph, A, "reminders/9", ["src/quiet.py"]))

    def test_verify(self):
        write(self.repo, brief.VERIFY_FILE, py("pass") + "\n")
        brief.take(self.repo, self.graph, A, "reminders/1.1", [])
        write(self.repo, "src/reminder.py", "def send(day='monday'):\n    return [day]\n")
        text, ok = brief.verify_session(self.repo, self.graph, A)
        self.assertTrue(ok, text)
        self.assertIn("Verify reminders/1.1: passed", text)
        self.assertIn("docs/guide.md mentions src/reminder.py and was not updated", text)
        self.assertIn("specs/reminders/design.md mentions src/reminder.py and was not updated", text)
        self.assertIn("reminders/1.1 is ticked, but its lines in specs/reminders/tasks.md were not revised", text)
        self.assertIn("ok     log check: 0 errors", text)
        self.assertIn("last verify: passed", coord.format_board(coord.board(self.repo)))
        write(self.repo, brief.VERIFY_FILE, py("raise SystemExit(3)") + "\n")
        text, ok = brief.verify_session(self.repo, self.graph, A)
        self.assertFalse(ok)
        self.assertIn("failed (exit 3)", text)
        self.assertIn("last verify: FAILED", coord.format_board(coord.board(self.repo)))

    def test_verify_with_nothing_taken(self):
        text, ok = brief.verify_session(self.repo, self.graph, B)
        self.assertTrue(ok)
        self.assertIn("no verification command", text)
        self.assertEqual(coord.board(self.repo).sessions, [])               # nothing put on the board


class CoupledTests(unittest.TestCase):
    """Files that usually change with a task's files, in its brief and on the board (a warning, never a stop)."""

    @classmethod
    def setUpClass(cls):
        from bitabu.build import build
        cls.tmp = tempfile.TemporaryDirectory()
        cls.repo = Path(cls.tmp.name) / "co-repo"
        cls.repo.mkdir()
        git(cls.repo, "init", "-q", "-b", "main")
        write(cls.repo, "specs/shop/requirements.md", "# Requirements\n\n### Requirement 1: Shop\n\n"
                                                      "#### Acceptance Criteria\n\n1. THE shop SHALL sell.\n")
        write(cls.repo, "specs/shop/tasks.md", "# Tasks\n\n- [ ] 1. Sell in `src/a.py`\n  - _Requirements: 1.1_\n")
        for name in ("a", "b", "c", "d"):
            write(cls.repo, f"src/{name}.py", f"{name.upper()} = 1\n")
        git(cls.repo, "add", "-A")
        git(cls.repo, "commit", "-qm", "skeleton")                                  # a, b, c, d together once
        for name, value in (("a", 2), ("b", 2)):
            write(cls.repo, f"src/{name}.py", f"{name.upper()} = {value}\n")
        git(cls.repo, "add", "-A")
        git(cls.repo, "commit", "-qm", "a and b again")                             # a and b: 2 together
        for i in range(50):                                                         # more than 50 files: not counted
            write(cls.repo, f"gen/f{i}.py", "X = 1\n")
        write(cls.repo, "src/a.py", "A = 3\n")
        write(cls.repo, "src/c.py", "C = 3\n")
        git(cls.repo, "add", "-A")
        git(cls.repo, "commit", "-qm", "big generated change")
        cls.graph = Path(cls.tmp.name) / "graph"
        build(cls.repo, cls.graph, importer="builtin")

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def tearDown(self):
        coord.store_path(self.repo).unlink(missing_ok=True)

    def test_brief_lists_files_that_change_together(self):
        b = brief.make(self.repo, self.graph, "shop/1")
        self.assertEqual(b.routes, ["src/a.py"])
        self.assertEqual(b.coupled, [("src/b.py", 2)])                               # c and d: once, or in the big one
        self.assertIn("  changes with: src/b.py (2 commits together)", brief.format_brief(b))

    def test_another_chat_holding_one_is_said_never_stopped(self):
        coord.claim(self.repo, B, "other work", ["src/b.py"])
        text = brief.take(self.repo, self.graph, A, "shop/1", [])
        self.assertIn("changes with: src/b.py (2 commits together), held by chat bbbb2222", text)
        self.assertIn("(other work)", text)
        board = coord.format_board(coord.board(self.repo))
        self.assertIn("shop/1 changes with src/b.py (2 commits together), held by chat bbbb2222", board)
        payload = {"session_id": A, "cwd": str(self.repo), "tool_input": {"file_path": str(self.repo / "src/a.py")}}
        self.assertIsNone(hooks.handle("pre-edit", payload))                        # a warning, never a stop
