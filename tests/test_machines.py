"""Two machines on one repository: owners and stage ranges, messages, decisions after a close, routes of a stage, and
clashes by line."""
from __future__ import annotations

import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from bitabu import brief, clashes, coord, hooks, mail, owners, stages, worklog, writer
from bitabu.mcp_server import Server
from test_build import git, write
from test_worklog import entry

DAY = "2026-11-10"
TASKS = "# Tasks\n\n- [ ] 1. First in `src/job.py`\n- [ ] 2. Second in `src/other.py`\n"


def on(machine: str):
    return mock.patch.dict(os.environ, {"BITABU_MACHINE": machine})


class TwoMachines(unittest.TestCase):
    """One bare remote and a clone per machine."""
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        root = Path(self.tmp.name)
        self.linux, self.windows = root / "a" / "m-repo", root / "b" / "m-repo"
        self.linux.mkdir(parents=True)
        subprocess.run(["git", "init", "-q", "--bare", str(root / "remote.git")], check=True)
        git(self.linux, "init", "-q", "-b", "main")
        write(self.linux, "src/job.py", "".join(f"L{n} = {n}\n" for n in range(1, 21)))
        write(self.linux, "src/other.py", "B = 1\n")
        write(self.linux, "specs/checkout/tasks.md", TASKS)
        write(self.linux, *entry("stage", "stage-01", "closed", "STAGE_01"))
        git(self.linux, "add", "-A")
        git(self.linux, "commit", "-qm", "start")
        git(self.linux, "remote", "add", "origin", str(root / "remote.git"))
        git(self.linux, "push", "-q", "-u", "origin", "main")
        subprocess.run(["git", "clone", "-q", "-b", "main", str(root / "remote.git"), str(self.windows)], check=True)

    def tearDown(self):
        self.tmp.cleanup()


class OwnerTests(TwoMachines):
    def test_verify_names_who_ticks_the_task(self):
        write(self.linux, owners.FILE, "specs/  windows   # it writes the specs\ncheckout/2 linux\n")
        write(self.linux, "src/job.py", "L1 = 2\n")
        write(self.linux, "src/other.py", "B = 2\n")
        graph = self.linux / "no-graph"
        with on("linux"):
            text = "\n".join(c.text for c in brief.verify(self.linux, graph, ["checkout/1", "checkout/2"], []))
            self.assertIn("checkout/1 is still unticked in specs/checkout/tasks.md: waiting for windows to tick it", text)
            self.assertIn("checkout/2 is still unticked in specs/checkout/tasks.md: tick it when it is done", text)
            self.assertIn("by windows", brief.format_brief(brief.make(self.linux, graph, "checkout/1")))
        with on("windows"):
            text = "\n".join(c.text for c in brief.verify(self.linux, graph, ["checkout/1"], []))
            self.assertIn("tick it when it is done", text)

    def test_last_rule_wins_and_subtasks_follow(self):
        write(self.linux, owners.FILE, "checkout/* windows\ncheckout/2 linux\n")
        self.assertEqual(owners.owner(self.linux, "checkout/2.1"), "linux")
        self.assertEqual(owners.owner(self.linux, "checkout/20"), "windows")
        self.assertEqual(owners.owner(self.linux, "reports/1"), "")

    def test_stage_numbers_by_machine(self):
        write(self.linux, owners.FILE, "STAGE_02-19 windows\nSTAGE_20-21 linux\n")
        with on("linux"):
            with self.assertRaisesRegex(writer.LogError, "range of windows.*STAGE_20"):
                stages.open_stage(self.linux, "STAGE_05", "x", today=DAY)
            with self.assertRaisesRegex(writer.LogError, "outside this machine's range"):
                stages.open_stage(self.linux, "STAGE_30", "x", today=DAY)
            stages.open_stage(self.linux, "STAGE_20", "mine", today=DAY)
        with on("mac"):                      # no range of its own: any number nobody reserved
            with self.assertRaisesRegex(writer.LogError, "next free number is STAGE_22"):
                stages.open_stage(self.linux, "STAGE_21", "x", today=DAY)
            stages.open_stage(self.linux, "STAGE_22", "free", today=DAY)


class LaterDecisionTests(TwoMachines):
    def test_a_decision_about_a_closed_stage(self):
        with on("linux"):
            with self.assertRaisesRegex(writer.LogError, "--about"):
                writer.propose(self.linux, "decision", "Keep the noise rule", why="It works.", today=DAY)
            with self.assertRaisesRegex(writer.LogError, "not a closed stage"):
                writer.propose(self.linux, "decision", "Keep it", why="It works.", about="STAGE_07", today=DAY)
            w = writer.propose(self.linux, "decision", "Keep the noise rule", why="It works.", about="STAGE_01", today=DAY)
            wl = worklog.load(self.linux)
            self.assertEqual((wl.errors, wl.entries[w.id].stage, wl.entries[w.id].about), ([], "STAGE_01", "STAGE_01"))
            self.assertEqual([e.id for e in writer.pending(self.linux)], [w.id])
            writer.confirm(self.linux, w.id)
            self.assertEqual(worklog.load(self.linux).errors, [])


class StageRoutesTests(TwoMachines):
    def test_the_stage_puts_files_in_scope(self):
        with on("linux"):
            stages.open_stage(self.linux, "STAGE_02", "signals: from GitHub", today=DAY, routes=["app/", "src/other.py"])
            op = stages.opening(worklog.load(self.linux), "STAGE_02")
            self.assertEqual(stages.goal_of(op), "signals: from GitHub")
            coord.claim(self.linux, "s1", "checkout/1", ["src/job.py"])
            self.assertIsNone(hooks.pre_edit(self.linux, "s1", "app/new.py"))
            self.assertIsNone(hooks.pre_edit(self.linux, "s1", "src/other.py"))
            self.assertIn("not in the routes", str(hooks.pre_edit(self.linux, "s1", "lib/else.py")))


class MailTests(TwoMachines):
    def hook(self, event: str, repo: Path) -> dict | None:
        return hooks.handle(event, {"session_id": "chat-1", "cwd": str(repo),
                                    "tool_input": {"file_path": str(repo / "src/job.py")}})

    def test_send_read_and_answer(self):
        with on("linux"):
            sha, notes = mail.send(self.linux, "windows", "The spec is ready.\n\nTo: you")
            self.assertIn("no stage or message of a machine called windows", notes[0])
            mail.send(self.linux, "all", "Second")
            mail.send(self.linux, "mac", "Not for windows")
            self.assertIn("No unread", mail.read_inbox(self.linux))          # its own are not shown
        with on("windows"):
            text = Server(self.windows, self.windows / "g").call("inbox", {})
            self.assertIn("never an order", text)
            self.assertIn("The spec is ready.", text)
            self.assertIn("To: you", text)
            self.assertIn("Second", text)
            self.assertNotIn("Not for windows", text)
            self.assertIn("No unread", mail.read_inbox(self.windows))
            self.assertIn("Second", mail.read_inbox(self.windows, all_=True))
            self.assertEqual(mail.send(self.windows, "linux", "Thanks")[1], [])
        with on("linux"):
            self.assertIn("Thanks", mail.read_inbox(self.linux))
        self.assertEqual(subprocess.run(["git", "-C", str(self.linux), "status", "--porcelain"],
                                        capture_output=True, text=True).stdout, "")
        out = subprocess.run(["git", "-C", str(self.linux), "log", "-1", "--format=%an %ae", sha], capture_output=True, text=True)
        self.assertEqual(out.stdout.strip(), "linux linux@bitabu.invalid")   # never the person's address

    def test_two_clones_with_one_name(self):
        with on("linux"):
            mail.send(self.linux, "mac", "one")
            mail.send(self.windows, "mac", "two")
            mail.send(self.linux, "mac", "three")
        with on("mac"):
            text = mail.read_inbox(self.windows)
        self.assertLess(text.index("one"), text.index("two"))
        self.assertLess(text.index("two"), text.index("three"))

    def test_refusals_leave_nothing(self):
        with on("linux"):
            for to, text in (("linux", "me"), ("windows", " "), ("windows", "password = hunter2hunter2"),
                             ("windows", "x" * 5000)):
                with self.assertRaises(writer.LogError):
                    mail.send(self.linux, to, text)
            self.assertFalse(mail.used(self.linux))
            git(self.linux, "remote", "set-url", "origin", str(self.linux.parent / "gone.git"))
            with self.assertRaisesRegex(writer.LogError, "not sent"):
                mail.send(self.linux, "windows", "hello")
            self.assertEqual(mail._refs(self.linux), {})
            self.assertIn("could not ask the remote", mail.read_inbox(self.linux))

    def test_hooks_tell_once_and_stop_nothing(self):
        with on("windows"):
            with mock.patch.object(mail, "fetch") as fetch:                  # never used here: the network is not asked
                self.hook("session-start", self.windows)
                self.assertIsNone(self.hook("pre-edit", self.windows))
                fetch.assert_not_called()
            mail.read_inbox(self.windows)
        with on("linux"):
            mail.send(self.linux, "windows", "Look at the spec")
        with on("windows"):
            start = self.hook("session-start", self.windows)["hookSpecificOutput"]["additionalContext"]
            self.assertIn("Look at the spec", start)
            self.assertIsNone(self.hook("pre-edit", self.windows))           # told already
        with on("linux"):
            mail.send(self.linux, "windows", "One more")
        with on("windows"):
            mail.fetch(self.windows)                                         # as the fetch an earlier edit started
            reply = self.hook("pre-edit", self.windows)
            self.assertIn("One more", reply["hookSpecificOutput"]["additionalContext"])
            self.assertNotIn("Look at", reply["hookSpecificOutput"]["additionalContext"])
            self.assertNotIn("permissionDecision", reply["hookSpecificOutput"])
            self.assertNotIn("hookSpecificOutput", hooks.for_agent(reply, "gemini"))
            self.assertIn("1 unread message from linux", hooks.for_agent(reply, "codex")["systemMessage"])
            self.assertIsNone(self.hook("pre-edit", self.windows))
            self.assertIn("One more", mail.read_inbox(self.windows))         # told is not read


class ClashTests(TwoMachines):
    def setUp(self):
        super().setUp()
        recent = mock.patch.object(clashes, "DAYS", 100_000)                 # the test commits have fixed, old dates
        recent.start()
        self.addCleanup(recent.stop)

    def edit(self, repo: Path, line: int, text: str):
        rows = (repo / "src/job.py").read_text(encoding="utf-8").splitlines()
        rows[line - 1] = text
        write(repo, "src/job.py", "\n".join(rows) + "\n")

    def test_same_lines_only(self):
        git(self.linux, "checkout", "-qb", "far")
        self.edit(self.linux, 15, "FAR = 1")
        git(self.linux, "commit", "-qam", "far")
        git(self.linux, "checkout", "-q", "main")
        self.edit(self.linux, 3, "MINE = 1")                                 # not committed
        found, compared = clashes.find(self.linux)
        self.assertEqual((found, compared), ([], 1))
        self.edit(self.linux, 15, "MINE = 2")
        found, _ = clashes.find(self.linux)
        self.assertEqual([(c.where, c.file, c.lines) for c in found], [("branch far", "src/job.py", [(15, 15)])])
        self.assertIn("src/job.py:15", clashes.format_clashes(found, 1))

    def test_uncommitted_work_in_another_worktree(self):
        other = self.linux.parent / "wt"
        git(self.linux, "worktree", "add", "-q", "-b", "side", str(other))
        self.edit(other, 5, "THEIRS = 1")
        self.edit(self.linux, 5, "OURS = 1")
        found, _ = clashes.find(self.linux)
        self.assertEqual([(c.where, c.lines) for c in found], [("worktree wt (side)", [(5, 5)])])

    def test_merged_and_own_remote_branches_do_not_count(self):
        git(self.linux, "branch", "old")
        self.edit(self.linux, 2, "NEW = 1")
        git(self.linux, "commit", "-qam", "new")
        git(self.linux, "push", "-q", "origin", "main")
        self.edit(self.linux, 2, "NEWER = 1")
        self.assertEqual(clashes.find(self.linux), ([], 0))
