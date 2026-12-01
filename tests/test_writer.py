"""Writing to the log: propose, supersede, confirm. Entries are never edited otherwise."""
from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path

from bitabu import worklog, writer
from bitabu.mcp_server import Server
from test_build import git, write
from test_worklog import M, entry

DAY = "2026-11-05"


class WriterTests(unittest.TestCase):
    def setUp(self):
        os.environ["BITABU_MACHINE"] = "Laptop Linux"
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = Path(self.tmp.name) / "w-repo"
        self.repo.mkdir()
        git(self.repo, "init", "-q", "-b", "main")
        write(self.repo, "src/old.py", "A = 1\n")
        for path, text in [entry("stage", "stage-01", "closed", "STAGE_01"),
                           entry("stage", "stage-02a", "open", "STAGE_02A"),
                           entry("decision", "weekly", "confirmed", "STAGE_01", ["src/old.py"],
                                 body="Run weekly.\nWhy: cheap.")]:
            write(self.repo, path, text)
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-qm", "start")
        git(self.repo, "mv", "src/old.py", "src/job.py")
        git(self.repo, "commit", "-qm", "rename")

    def tearDown(self):
        os.environ.pop("BITABU_MACHINE", None)
        self.tmp.cleanup()

    def propose(self, *args, **kw):
        return writer.propose(self.repo, *args, today=DAY, **kw)

    def test_propose_fills_what_the_code_knows(self):
        w = self.propose("decision", "Send the reminder on Monday and Tuesday",
                         why="Several clients send on Tuesday.", affects=["./src/job.py"])
        self.assertEqual(w.id, f"{DAY}-laptop-linux-send-reminder-monday-tuesday")
        self.assertEqual(w.stage, "STAGE_02A")  # the open stage
        text = (self.repo / w.path).read_bytes().decode()
        self.assertNotIn("\r\n", text)
        e = worklog.load(self.repo).entries[w.id]
        self.assertEqual((e.type, e.status, e.affects), ("decision", "proposed", ["src/job.py"]))
        self.assertIn("Why: Several clients send on Tuesday.", e.body)
        self.assertEqual(worklog.check(self.repo)[0].errors, [])

    def test_refusals(self):
        cases = [
            (("decision", "No reason given"), {}, "needs its reason"),
            (("stage", "Open a stage"), {}, "type must be one of"),
            (("pitfall", "Ghost file"), {"affects": ["src/ghost.py"]}, "does not exist in the repository"),
            (("decision", "Replace nothing", ), {"why": "x", "supersedes": "nope"}, "supersedes nope"),
            (("decision", "In a closed stage"), {"why": "x", "stage": "STAGE_01"}, "STAGE_01 is closed"),
            (("pitfall", "Wrong kind of replacement"), {"supersedes": f"{M}-weekly"}, "cannot supersede"),
        ]
        for args, kw, message in cases:
            with self.subTest(message):
                with self.assertRaises(writer.LogError) as ctx:
                    self.propose(*args, **kw)
                self.assertIn(message, str(ctx.exception))
        self.assertEqual(len(worklog.load(self.repo).entries), 3)  # nothing was written

    def test_renamed_path_is_recorded_as_today(self):
        w = self.propose("pitfall", "Never run it twice", affects=["src/old.py"])
        self.assertEqual(worklog.load(self.repo).entries[w.id].affects, ["src/job.py"])
        self.assertIn("src/old.py was renamed; recorded as src/job.py", w.notes)

    def test_supersede_then_confirm(self):
        w = self.propose("decision", "Run twice a week", why="Clients asked.", supersedes=f"{M}-weekly")
        wl = worklog.load(self.repo)
        self.assertFalse(wl.current(f"{M}-weekly"))
        self.assertEqual([e.id for e in writer.pending(self.repo)], [w.id])
        with self.assertRaises(writer.LogError):  # already superseded: supersede the one in force
            self.propose("decision", "Run daily", why="x", supersedes=f"{M}-weekly")
        self.assertEqual(writer.confirm(self.repo, "run-twice-week"), w.id)  # by unique topic
        self.assertEqual(worklog.load(self.repo).entries[w.id].status, "confirmed")
        self.assertEqual(writer.pending(self.repo), [])
        with self.assertRaises(writer.LogError):
            writer.confirm(self.repo, w.id)  # only once
        old = (self.repo / wl.entries[f"{M}-weekly"].path).read_text(encoding="utf-8")
        self.assertIn("status: confirmed", old)  # the old entry was not touched

    def test_same_topic_twice_gets_a_new_id(self):
        a = self.propose("pitfall", "Watch the time zone")
        b = self.propose("pitfall", "Watch the time zone")
        self.assertEqual(b.id, a.id + "-2")

    def test_agents_propose_but_cannot_confirm(self):
        server = Server(self.repo, Path(self.tmp.name) / "no-graph")
        names = {t["name"] for t in server.handle({"jsonrpc": "2.0", "id": 1, "method": "tools/list"})
                 ["result"]["tools"]}
        self.assertIn("propose_decision", names)
        self.assertFalse(any("confirm" in n for n in names))
        reply = server.handle({"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {
            "name": "propose_decision",
            "arguments": {"text": "Keep one open period per client", "why": "Two confuse the client.",
                          "affects": ["src/job.py"]}}})
        text = reply["result"]["content"][0]["text"]
        self.assertFalse(reply["result"]["isError"], text)
        self.assertIn("waiting for their approval", text)
        bad = server.handle({"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {
            "name": "propose_pitfall", "arguments": {"text": "x", "affects": ["nope.py"]}}})
        self.assertTrue(bad["result"]["isError"])


class SlugTests(unittest.TestCase):
    def test_slug(self):
        self.assertEqual(writer.slugify("Un solo período abierto por cliente"), "solo-periodo-abierto-cliente")
        self.assertEqual(writer.slugify("!!!"), "entry")


if __name__ == "__main__":
    unittest.main()
