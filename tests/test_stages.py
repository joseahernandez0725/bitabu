"""Opening and closing stages: the draft comes from the log and git, the person reviews, then it closes."""
from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path

from bitabu import stages, worklog, writer
from test_build import git, write
from test_worklog import M, entry

DAY = "2026-11-10"


class StageTests(unittest.TestCase):
    def setUp(self):
        os.environ["BITABU_MACHINE"] = "box"
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = Path(self.tmp.name) / "s-repo"
        self.repo.mkdir()
        git(self.repo, "init", "-q", "-b", "main")
        write(self.repo, "src/job.py", "A = 1\n")
        write(self.repo, *entry("stage", "stage-01", "closed", "STAGE_01"))
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-qm", "start")

    def tearDown(self):
        os.environ.pop("BITABU_MACHINE", None)
        self.tmp.cleanup()

    def commit(self, message: str):
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-qm", message)

    def test_full_cycle(self):
        w = stages.open_stage(self.repo, "STAGE_02A", "Weekly reminders for every client", today=DAY)
        self.assertEqual(w.id, f"{DAY}-box-stage-02a-weekly-reminders-every-client")
        self.commit("open 02A")
        with self.assertRaises(writer.LogError):  # one open stage at a time
            stages.open_stage(self.repo, "STAGE_02B", "Something else", today=DAY)

        write(self.repo, "src/job.py", "A = 2\n")
        d = writer.propose(self.repo, "decision", "Send on Monday", why="Clients read mail on Monday.",
                           affects=["src/job.py"], today=DAY)
        self.commit("reminder on Monday")
        with self.assertRaises(writer.LogError) as ctx:  # proposed entries block closing
            stages.close_stage(self.repo, today=DAY)
        self.assertIn(d.id, str(ctx.exception))
        writer.confirm(self.repo, d.id)
        self.assertIn("ready to close", stages.status(self.repo))

        first = stages.close_stage(self.repo, today=DAY)  # 1st run: a draft, nothing closed
        self.assertTrue(first.drafted)
        self.assertEqual(first.doc, "docs/stages/STAGE_02A-weekly-reminders-every-client.md")
        text = (self.repo / first.doc).read_text(encoding="utf-8")
        self.assertIn("Goal when it opened: Weekly reminders for every client", text)
        self.assertTrue(text.startswith("# STAGE_02A — Weekly reminders for every client\n"))
        self.assertIn(f"`{d.id}` — Send on Monday", text)
        self.assertIn("reminder on Monday", text)          # commits of the stage
        self.assertIn("- `src/job.py`", text)               # files of the stage
        self.assertNotIn("open 02A", text)                  # the opening commit belongs to the previous work
        self.assertNotIn("STAGE_02A", worklog.load(self.repo).closed_stages())

        second = stages.close_stage(self.repo, today=DAY)   # unreviewed draft: refused
        self.assertFalse(second.entry)
        self.assertTrue(any("still a draft" in p for p in second.problems))

        reviewed = (text.replace("_One paragraph: what was built or learned, and why it matters._",
                                 "Reminders now go out on Monday.")
                    .replace("_What is left, and what the next stage starts with._", "Nothing.")
                    .replace(next(l for l in text.splitlines() if l.startswith(stages.DRAFT_MARK)), ""))
        (self.repo / first.doc).write_text(reviewed + "\nSee `src/gone.py`.\n", encoding="utf-8")
        third = stages.close_stage(self.repo, today=DAY)    # a path that does not exist
        self.assertIn("mentions `src/gone.py`, which does not exist", third.problems)

        reviewed += "\nRequirement `reminders/1.2` is a spec key, not a file.\n"
        write(self.repo, "docs/measurements/2026-11-10-sample.md", "numbers\n")       # a dated file name…
        reviewed += "- `docs/measurements/2026-11-10-sample.md`\n"                    # …is not an entry id
        (self.repo / first.doc).write_text(reviewed, encoding="utf-8")
        last = stages.close_stage(self.repo, today=DAY)
        self.assertEqual(last.problems, [])
        self.assertEqual(last.entry, f"{DAY}-box-stage-02a-closed")
        wl = worklog.load(self.repo)
        self.assertIn("STAGE_02A", wl.closed_stages())
        self.assertFalse(wl.current(w.id))                  # the closing entry supersedes the opening one
        self.assertEqual(wl.errors, [])
        self.assertIn("No open stage", stages.status(self.repo))
        with self.assertRaises(writer.LogError):
            writer.propose(self.repo, "pitfall", "Late note", today=DAY)  # nothing open to add to

    def test_opening_shares_a_commit_with_the_work(self):
        stages.open_stage(self.repo, "STAGE_02A", "bitabu reminders: weekly, for every client", today=DAY)
        write(self.repo, "src/job.py", "A = 2\n")
        self.commit("reminders, with the opening")           # opening and work in one commit
        text = (self.repo / stages.close_stage(self.repo, today=DAY).doc).read_text(encoding="utf-8")
        self.assertIn("reminders, with the opening", text)   # that commit is the stage's
        self.assertIn("- `src/job.py`", text)
        self.assertTrue(text.startswith("# STAGE_02A — bitabu reminders: weekly, for every client\n"))  # no capital added

    def test_last_closed_is_the_latest_not_the_highest_name(self):
        for name in ("STAGE_07", "STAGE_05J"):              # 07 closed first, 05J after it, on the same day
            stages.open_stage(self.repo, name, f"work of {name}", today=DAY)
            self.commit(f"open {name}")
            doc = self.repo / stages.close_stage(self.repo, today=DAY).doc
            text = doc.read_text(encoding="utf-8")
            text = (text.replace("_One paragraph: what was built or learned, and why it matters._", "Done.")
                    .replace("_What is left, and what the next stage starts with._", "Nothing.")
                    .replace(next(l for l in text.splitlines() if l.startswith(stages.DRAFT_MARK)), ""))
            doc.write_text(text, encoding="utf-8")
            self.assertTrue(stages.close_stage(self.repo, today=DAY).entry)
            self.commit(f"close {name}")
        self.assertIn("Last closed: STAGE_05J.", stages.status(self.repo))

    def test_long_title_is_cut_where_a_clause_ends(self):
        goal = "Graph view extras: bitabu graph --serve refreshing every 5 s, a pulse on claimed tasks, last activity time, search"
        self.assertEqual(stages.stage_title(goal), "Graph view extras: bitabu graph --serve refreshing every 5 s, a pulse on claimed tasks")
        self.assertEqual(stages.stage_title("Repository details: About text, topics, rename organized-work to bitabu"),
                         "Repository details: About text, topics, rename organized-work to bitabu")   # fits: kept whole
        self.assertTrue(stages.stage_title("word " * 40).endswith(" …"))

    def test_refusals(self):
        for name, goal, message in [("stage 3", "x", "is not STAGE_"), ("STAGE_01", "x", "already closed"),
                                    ("STAGE_02", "  ", "what the stage is for")]:
            with self.subTest(message):
                with self.assertRaises(writer.LogError) as ctx:
                    stages.open_stage(self.repo, name, goal, today=DAY)
                self.assertIn(message, str(ctx.exception))
        with self.assertRaises(writer.LogError):
            stages.close_stage(self.repo, today=DAY)        # nothing open


if __name__ == "__main__":
    unittest.main()
