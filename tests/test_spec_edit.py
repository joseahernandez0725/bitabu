"""Level 3: the agent proposes new wording for a requirement or task; only a person applies it."""
from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path

from bitabu import spec_edit, worklog, writer
from bitabu.mcp_server import Server
from test_build import REQUIREMENTS, TASKS_OPEN, git, write
from test_worklog import entry

DAY = "2026-11-12"


class SpecEditTests(unittest.TestCase):
    def setUp(self):
        os.environ["BITABU_MACHINE"] = "box"
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = Path(self.tmp.name) / "e-repo"
        self.repo.mkdir()
        git(self.repo, "init", "-q", "-b", "main")
        write(self.repo, "specs/reminders/requirements.md", REQUIREMENTS)
        write(self.repo, "specs/reminders/tasks.md", TASKS_OPEN)
        write(self.repo, *entry("stage", "stage-03", "open", "STAGE_03"))
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-qm", "start")
        self.req = self.repo / "specs/reminders/requirements.md"

    def tearDown(self):
        os.environ.pop("BITABU_MACHINE", None)
        self.tmp.cleanup()

    def test_locate(self):
        it = spec_edit.locate(self.repo, "requirement", "reminders/1.2")
        self.assertEqual(it.text, "THE reminder SHALL name the open period\n   and nothing else.")
        self.assertEqual(spec_edit.locate(self.repo, "requirement", "reminders/1").text, "Weekly reminder")
        self.assertEqual(spec_edit.locate(self.repo, "task", "reminders/1.1").text,
                         "Send on Monday in `src/reminder.py`")
        self.assertIn("_Requirements: 1.1 to 1.2_", spec_edit.locate(self.repo, "task", "reminders/1.1").block)
        for kind, key in (("requirement", "reminders/9.1"), ("requirement", "reminders/1.7"),
                          ("task", "reminders/5"), ("requirement", "nope/1.1")):
            with self.subTest(key), self.assertRaises(writer.LogError):
                spec_edit.locate(self.repo, kind, key)

    def test_monday_to_monday_and_tuesday(self):
        """The plan's example: the code now also sends on Tuesday; the spec follows only when approved."""
        before = self.req.read_text(encoding="utf-8")
        w = spec_edit.propose_change(self.repo, "requirement", "reminders/1.1",
                                     "THE reminder SHALL go out on Monday, and again on Tuesday if nothing was sent.",
                                     why="Several clients send on Tuesday.", evidence="abc1234", today=DAY)
        self.assertEqual(self.req.read_text(encoding="utf-8"), before)  # proposing changes nothing
        e = worklog.load(self.repo).entries[w.id]
        self.assertEqual((e.type, e.status, e.target, e.evidence, e.affects),
                         ("change", "proposed", "requirement reminders/1.1", "abc1234",
                          ["specs/reminders/requirements.md"]))
        self.assertEqual(worklog.check(self.repo)[0].errors, [])
        with self.assertRaises(writer.LogError):   # log confirm would approve without editing
            writer.confirm(self.repo, w.id)

        entry_id, path = spec_edit.apply_change(self.repo, w.id)
        after = self.req.read_text(encoding="utf-8")
        self.assertIn("1. THE reminder SHALL go out on Monday, and again on Tuesday if nothing was sent.", after)
        self.assertNotIn("SHALL go out on Monday.\n", after)
        self.assertEqual(after.replace(
            "THE reminder SHALL go out on Monday, and again on Tuesday if nothing was sent.",
            "THE reminder SHALL go out on Monday."), before)  # nothing else moved
        self.assertEqual(worklog.load(self.repo).entries[w.id].status, "confirmed")
        with self.assertRaises(writer.LogError):
            spec_edit.apply_change(self.repo, w.id)       # only once

    def test_multiline_criterion_and_task_title(self):
        spec_edit.apply_change(self.repo, spec_edit.propose_change(
            self.repo, "requirement", "reminders/1.2", "THE reminder SHALL name the open period.",
            why="Shorter.", today=DAY).id)
        text = self.req.read_text(encoding="utf-8")
        self.assertIn("2. THE reminder SHALL name the open period.\n\n### Requirement 2", text)
        spec_edit.apply_change(self.repo, spec_edit.propose_change(
            self.repo, "task", "reminders/1.1", "Send on Monday and Tuesday", why="Code changed.",
            old="Send on Monday", today=DAY).id)
        tasks = (self.repo / "specs/reminders/tasks.md").read_text(encoding="utf-8")
        self.assertIn("  - [ ] 1.1 Send on Monday and Tuesday in `src/reminder.py`\n    - _Requirements: 1.1 to 1.2_",
                      tasks)

    def test_stale_proposal_and_reject(self):
        w = spec_edit.propose_change(self.repo, "requirement", "reminders/2.1", "THE reminder SHALL wait until 8 am.",
                                     why="Quiet hours changed.", today=DAY)
        self.req.write_text(self.req.read_text(encoding="utf-8").replace("never go out at night",
                                                                         "not go out at night"), encoding="utf-8")
        with self.assertRaises(writer.LogError) as ctx:   # someone edited the spec meanwhile
            spec_edit.apply_change(self.repo, w.id)
        self.assertIn("changed since the proposal", str(ctx.exception))
        self.assertEqual(spec_edit.reject_change(self.repo, w.id), w.id)
        self.assertEqual(worklog.load(self.repo).entries[w.id].status, "rejected")
        self.assertEqual(writer.pending(self.repo), [])

    def test_refusals(self):
        for kw, message in [({"why": ""}, "needs its reason"), ({"old": "Tuesday"}, "appears 0 times"),
                            ({"evidence": "not a sha"}, "commit sha")]:
            args = {"why": "x", **kw}
            with self.subTest(message), self.assertRaises(writer.LogError) as ctx:
                spec_edit.propose_change(self.repo, "requirement", "reminders/1.1", "New.", today=DAY, **args)
            self.assertIn(message, str(ctx.exception))

    def test_crlf_spec_keeps_its_line_endings(self):
        self.req.write_bytes(self.req.read_text(encoding="utf-8").replace("\n", "\r\n").encode())
        spec_edit.apply_change(self.repo, spec_edit.propose_change(
            self.repo, "requirement", "reminders/1.1", "THE reminder SHALL go out on Tuesday.", why="x", today=DAY).id)
        raw = self.req.read_bytes().decode()
        self.assertIn("1. THE reminder SHALL go out on Tuesday.\r\n", raw)
        self.assertNotIn("\n", raw.replace("\r\n", ""))

    def test_agent_proposes_over_mcp_but_cannot_apply(self):
        server = Server(self.repo, Path(self.tmp.name) / "no-graph")
        names = {t["name"] for t in server.handle({"jsonrpc": "2.0", "id": 1, "method": "tools/list"})
                 ["result"]["tools"]}
        self.assertTrue({"spec_item", "propose_spec_change"} <= names)
        self.assertFalse(any("apply" in n or "reject" in n or "confirm" in n for n in names))
        shown = server.call("spec_item", {"kind": "requirement", "key": "reminders/1.1"})
        self.assertIn("1. THE reminder SHALL go out on Monday.", shown)
        text = server.call("propose_spec_change", {"kind": "requirement", "key": "reminders/1.1",
                                                   "new": "THE reminder SHALL go out on Monday and Tuesday.",
                                                   "why": "Clients send on Tuesday."})
        self.assertIn("The spec was not changed", text)
        self.assertIn("SHALL go out on Monday.", self.req.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
