"""Opening and closing stages: the draft comes from the log and git, the person reviews, then it closes."""
from __future__ import annotations

import datetime
import io
import os
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

from bitabu import coord, stages, sync, worklog, writer
from bitabu.cli import main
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
        self.assertEqual(stages.stage_title(goal), "Graph view extras")
        self.assertEqual(stages.stage_title("Repository details: About text, topics, rename organized-work to bitabu"),
                         "Repository details: About text, topics")
        self.assertEqual(stages.stage_title("Weekly reminders, for every client"), "Weekly reminders, for every client")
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


class TwoMachinesTests(StageTests):
    """What two machines on one repository ran into (CoordiBu's list): stage numbers, open stages, paths, claims."""
    test_full_cycle = test_opening_shares_a_commit_with_the_work = test_refusals = None
    test_last_closed_is_the_latest_not_the_highest_name = test_long_title_is_cut_where_a_clause_ends = None

    def review(self, extra: str = "") -> Path:
        doc = self.repo / stages.close_stage(self.repo, today=DAY).doc
        text = doc.read_text(encoding="utf-8")
        text = (text.replace("_One paragraph: what was built or learned, and why it matters._", "Done. " + extra)
                .replace("_What is left, and what the next stage starts with._", "Nothing.")
                .replace(next(l for l in text.splitlines() if l.startswith(stages.DRAFT_MARK)), ""))
        doc.write_text(text, encoding="utf-8")
        return doc

    def run_cli(self, *args: str) -> tuple[int, str]:
        out = io.StringIO()
        with redirect_stdout(out), redirect_stderr(out):
            code = main(["--repo", str(self.repo), *args])
        return code, out.getvalue()

    def test_a_number_used_on_a_remote_branch_is_refused(self):
        git(self.repo, "switch", "-qc", "theirs")
        with mock.patch.dict(os.environ, BITABU_MACHINE="desk-top"):
            stages.open_stage(self.repo, "STAGE_05", "their work", today=DAY)
        self.commit("open 05")
        git(self.repo, "update-ref", "refs/remotes/origin/theirs", "HEAD")
        git(self.repo, "switch", "-q", "main")
        git(self.repo, "branch", "-qD", "theirs")           # only the remote branch has it now
        with self.assertRaises(writer.LogError) as ctx:
            stages.open_stage(self.repo, "STAGE_05", "my work", today=DAY)
        self.assertIn("STAGE_05 is already used on origin/theirs; the next free number is STAGE_06", str(ctx.exception))
        self.assertEqual(stages.open_stage(self.repo, "STAGE_06", "my work", today=DAY).stage, "STAGE_06")

    def test_one_open_stage_per_machine(self):
        with mock.patch.dict(os.environ, BITABU_MACHINE="desk-top"):
            stages.open_stage(self.repo, "STAGE_07", "their work", today=DAY)
        self.assertEqual(worklog.load(self.repo).entries[f"{DAY}-desk-top-stage-07-their-work"].machine, "desk-top")
        self.assertEqual(writer.open_stage(worklog.load(self.repo)), "STAGE_07")   # none of its own: theirs
        self.assertEqual(stages.close_stage(self.repo, today=DAY).opened_by, "desk-top")
        stages.open_stage(self.repo, "STAGE_02", "my work", today=DAY)             # theirs does not block mine
        with self.assertRaises(writer.LogError):
            stages.open_stage(self.repo, "STAGE_03", "more of mine", today=DAY)    # my own does
        d = writer.propose(self.repo, "pitfall", "Mine", affects=["src/job.py"], today=DAY)
        self.assertEqual(d.stage, "STAGE_02")
        self.assertIn("also open: STAGE_07, on desk-top", stages.status(self.repo))
        self.assertIn("- open stage: STAGE_02; also open: STAGE_07 (on desk-top)", sync.summary(self.repo))

    def test_paths_that_exist_somewhere_else(self):
        git(self.repo, "switch", "-qc", "theirs")
        write(self.repo, "app/README.md", "theirs\n")
        self.commit("their app")
        git(self.repo, "switch", "-q", "main")
        stages.open_stage(self.repo, "STAGE_02", "core package", today=DAY)
        self.commit("open 02")
        write(self.repo, "core/src/a.ts", "a\n")
        write(self.repo, "core/scripts/fixture.mjs", "b\n")
        write(self.repo, "other/lib/c.ts", "c\n")
        self.commit("core")
        git(self.repo, "rm", "-q", "other/lib/c.ts")
        write(self.repo, "other/lib/d.ts", "d\n")
        self.commit("other")
        self.review("`scripts/fixture.mjs`, `app/README.md`, `coordibu-demo:src/tax.ts`, `lib/gone.ts`, `lib/c.ts`")
        self.assertEqual(stages.close_stage(self.repo, today=DAY).problems,
                         ["mentions `lib/c.ts`, which does not exist", "mentions `lib/gone.ts`, which does not exist"])

    def test_close_and_commit(self):
        stages.open_stage(self.repo, "STAGE_02", "weekly job", today=DAY)
        self.commit("open 02")
        code, out = self.run_cli("stage", "close", "--commit")           # a draft closes nothing
        self.assertEqual(code, 1)
        self.assertIn("nothing committed", out)
        self.review("`src/gone.py`")
        head = git(self.repo, "rev-parse", "HEAD")
        code, out = self.run_cli("stage", "close", "--commit")           # refused: no commit
        self.assertEqual((code, git(self.repo, "rev-parse", "HEAD")), (1, head))
        self.assertIn("`other-repo:src/file.py`", out)
        doc = self.repo / "docs/stages/STAGE_02-weekly-job.md"
        doc.write_text(doc.read_text(encoding="utf-8").replace("`src/gone.py`", ""), encoding="utf-8")
        write(self.repo, "src/job.py", "A = 3\n")                       # unrelated work, staged: left alone
        git(self.repo, "add", "src/job.py")
        git(self.repo, "config", "user.name", "Test")
        git(self.repo, "config", "user.email", "test@example.invalid")
        code, out = self.run_cli("stage", "close", "--commit")
        self.assertEqual(code, 0, out)
        self.assertIn("1 other uncommitted changes were left out", out)
        self.assertEqual(git(self.repo, "log", "-1", "--format=%s").strip(),
                         "Close STAGE_02 with bitabu stage close: weekly job")
        files = git(self.repo, "show", "--name-only", "--format=", "HEAD").split()
        self.assertEqual(len(files), 2)
        self.assertIn("docs/stages/STAGE_02-weekly-job.md", files)

    def test_closing_lets_the_claims_of_the_stage_go(self):
        stages.open_stage(self.repo, "STAGE_02", "weekly job", today=DAY)
        self.commit("open 02")
        coord.claim(self.repo, "chat-a", "reminders/1", ["src/job.py"], stage="STAGE_02")
        coord.claim(self.repo, "chat-a", coord.EDIT_LEASE, ["src/edited.py"])
        coord.claim(self.repo, "chat-b", "reminders/2", ["src/b.py"], stage="STAGE_01")
        self.review()
        self.assertEqual(stages.close_stage(self.repo, today=DAY).released, 1)
        self.assertEqual(sorted(c["file"] for c in coord.board(self.repo).claims), ["src/b.py", "src/edited.py"])
        self.assertEqual(coord.outside_routes(self.repo, "chat-a", "src/new.py"), [])   # the old task is not named

    def test_dates_are_utc(self):
        now = datetime.datetime(2026, 12, 12, 21, 30, tzinfo=datetime.timezone(datetime.timedelta(hours=-8)))
        clock = mock.Mock(wraps=datetime.datetime)
        clock.now.side_effect = lambda tz=None: now.astimezone(tz)
        with mock.patch.object(writer._dt, "datetime", clock):
            self.assertEqual(writer.today_utc(), "2026-12-13")


if __name__ == "__main__":
    unittest.main()
