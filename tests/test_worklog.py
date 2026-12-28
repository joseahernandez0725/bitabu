"""The log (.worklog/): parsing, verification that follows renames, and its place in the graph."""
from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from bitabu import queries, worklog
from bitabu.build import build
from bitabu.relate_client import Relate
from test_build import git, write

M = "2026-11-01-box"


def entry(type_: str, topic: str, status: str, stage: str, affects=(), supersedes: str = "",
          body: str = "Something.") -> tuple[str, str]:
    folder = worklog.TYPES[type_]
    lines = ["---", f"type: {type_}", f"id: {M}-{topic}", f"status: {status}", f"stage: {stage}", "affects:"]
    lines += [f"  - {a}" for a in affects]
    lines += [f"supersedes: {supersedes}", "---", body, ""]
    return f".worklog/{folder}/{M}-{topic}.md", "\n".join(lines)


def make_repo(root: Path) -> Path:
    repo = root / "log-repo"
    repo.mkdir()
    git(repo, "init", "-q", "-b", "main")
    write(repo, "src/old_name.py", "X = 1\n")
    write(repo, "src/job.py", "def run():\n    pass\n")
    for path, text in [
        entry("stage", "stage-01", "closed", "STAGE_01"),
        entry("stage", "stage-02a", "open", "STAGE_02A"),
        entry("pitfall", "night-runs", "confirmed", "STAGE_01", ["src/job.py"],
              body="The job must never run at night: the bank closes its API."),
        entry("decision", "first-try", "confirmed", "STAGE_01", ["src/old_name.py"]),
        entry("decision", "second-try", "confirmed", "STAGE_02A", ["src/job.py"], f"{M}-first-try",
              body="Run the job once a week."),
        entry("decision", "forgotten", "proposed", "STAGE_01"),     # proposed in a closed stage
        entry("decision", "waiting", "proposed", "STAGE_02A", ["src/job.py"]),
    ]:
        write(repo, path, text)
    write(repo, ".worklog/decisions/2026-11-01-box-Bad_Name.md",
          "---\ntype: decision\nid: 2026-11-01-box-Bad_Name\nstatus: maybe\nstage: two\naffects:\n"
          "  - src/nowhere.py\nsupersedes: nobody\n---\nBroken on purpose.\n")
    write(repo, "docs/stage-01.md", f"# Stage 01\n\nWe chose {M}-first-try.\n")
    write(repo, "docs/stage-02a.md", f"# Stage 02A\n\n- `{M}-second-try` supersedes `{M}-first-try`\n")
    write(repo, "docs/stages/STAGE_01-old.md", f"# STAGE_01\n\nDecided `{M}-first-try`.\n")  # a closed snapshot
    git(repo, "add", "-A")
    git(repo, "commit", "-qm", "log")
    git(repo, "mv", "src/old_name.py", "src/new_name.py")
    git(repo, "commit", "-qm", "rename")
    return repo


class WorklogTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.repo = make_repo(Path(cls.tmp.name))
        cls.wl, cls.issues = worklog.check(cls.repo)
        cls.text = [str(i) for i in cls.issues]

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def has(self, level: str, fragment: str):
        self.assertTrue(any(t.startswith(level) and fragment in t for t in self.text),
                        f"no {level} with {fragment!r} in:\n" + "\n".join(self.text))

    def test_parsing(self):
        e = self.wl.entries[f"{M}-second-try"]
        self.assertEqual((e.type, e.status, e.stage, e.affects, e.supersedes),
                         ("decision", "confirmed", "STAGE_02A", ["src/job.py"], f"{M}-first-try"))
        self.assertEqual(e.title, "Run the job once a week.")
        self.assertEqual(e.date, "2026-11-01")

    def test_renames_are_followed(self):
        self.has("note", "affects src/old_name.py -> renamed to src/new_name.py")
        self.assertEqual(self.wl.resolve("src/old_name.py"), "src/new_name.py")
        self.assertFalse(any("old_name.py, which does not exist" in t for t in self.text))

    def test_broken_entry(self):
        for fragment in ("id is not <date>-<machine>-<topic>", "status 'maybe'", "stage 'two'",
                         "affects src/nowhere.py, which does not exist", "supersedes nobody"):
            self.has("error", fragment)

    def test_states(self):
        self.has("error", f"{M}-forgotten: still proposed, but STAGE_01 is closed")
        self.assertFalse(any(f"{M}-waiting: still proposed" in t for t in self.text))  # its stage is open
        self.assertFalse(self.wl.current(f"{M}-first-try"))
        self.assertTrue(self.wl.current(f"{M}-second-try"))

    def test_docs_citing_superseded_entries(self):
        self.has("warning", f"docs/stage-01.md: cites {M}-first-try, superseded by {M}-second-try")
        self.assertFalse(any("docs/stage-02a.md" in t for t in self.text))  # records the replacement itself
        # a closed stage snapshot is never edited: citing what was superseded later is a note, not a warning
        self.has("note", f"docs/stages/STAGE_01-old.md: snapshot cites {M}-first-try, since superseded by {M}-second-try")
        self.assertFalse(any(t.startswith("warning") and "STAGE_01-old" in t for t in self.text))

    def test_check_summarises_notes_and_lists_them_on_request(self):
        short = worklog.format_check(self.wl, self.issues)
        self.assertNotIn("note:", short)
        self.assertIn("1 affects paths followed through git renames", short)
        self.assertIn("nothing to fix: ", short)
        self.assertIn("1 citations in closed stage snapshots", short)
        verbose = worklog.format_check(self.wl, self.issues, verbose=True)
        self.assertIn("note: 2026-11-01-box-first-try: affects src/old_name.py -> renamed to src/new_name.py", verbose)

    def test_crlf_warning(self):
        e = worklog.parse_entry("---\r\ntype: pitfall\r\nid: x\r\n---\r\nBody\r\n", "x.md")
        self.assertTrue(e.crlf)
        self.assertEqual((e.type, e.body), ("pitfall", "Body"))


class WorklogGraphTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        root = Path(cls.tmp.name)
        cls.repo = make_repo(root)
        cls.graph = root / "graph"
        cls.result = build(cls.repo, cls.graph, importer="builtin")
        cls.db = Relate(cls.graph, read_only=True)

    @classmethod
    def tearDownClass(cls):
        cls.db.close()
        cls.tmp.cleanup()

    def test_entries_in_the_graph(self):
        rows = self.db.read("MATCH (n:Decision {id: $id})-[:SUPERSEDES]->(o:Decision) "
                            "RETURN o.id AS old, o.current AS old_current, n.current AS new_current",
                            id=f"{M}-second-try")
        self.assertEqual(rows, [{"old": f"{M}-first-try", "old_current": False, "new_current": True}])
        rows = self.db.read("MATCH (:Entry {id: $id})-[r:AFFECTS]->(f:File) RETURN f.path AS p, r.written_as AS w",
                            id=f"{M}-first-try")
        self.assertEqual(rows, [{"p": "log-repo/src/new_name.py", "w": "src/old_name.py"}])

    def test_context_for_brings_pitfalls_and_decisions(self):
        ctx = queries.context_for(self.db, "log-repo", "src/job.py")
        text = queries.format_context(ctx)
        self.assertIn("Pitfalls (read before editing):", text)
        self.assertIn("The job must never run at night", text)
        self.assertIn("Run the job once a week.", text)
        self.assertIn(f"{M}-waiting (proposed, not approved yet)", text)
        self.assertLess(text.index("Pitfalls"), text.index("Decisions in force"))

    def test_history_survives_a_rename(self):
        ctx = queries.context_for(self.db, "log-repo", "src/new_name.py")
        self.assertEqual([c["subject"] for c in ctx["recent_commits"]], ["rename", "log"])

    def test_who_knows_a_file_follows_renames(self):
        ctx = queries.context_for(self.db, "log-repo", "src/new_name.py")
        self.assertEqual([(p["name"], p["commits"]) for p in ctx["people"]], [("Test", 2)])

    def test_log_entries_are_not_stale_docs(self):
        kinds = {r["kind"] for r in queries.stale_docs(self.db)}
        self.assertFalse(kinds & {"worklog", "stage"})


class WhoKnowsTests(unittest.TestCase):
    """context_for names the people with the most commits on a file, and who wrote each entry in force."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        root = Path(cls.tmp.name)
        repo = cls.repo = root / "who-repo"
        repo.mkdir()
        git(repo, "init", "-q", "-b", "main")
        write(repo, "src/a.py", "A = 1\n")
        write(repo, *entry("stage", "stage-01", "open", "STAGE_01"))
        git(repo, "add", "-A")
        git(repo, "commit", "-qm", "start")                                   # Test: 1 commit on a.py
        for n in (2, 3):
            write(repo, "src/a.py", f"A = {n}\n")
            git(repo, "commit", "-qam", f"a {n}", "--author=Ana <ana@example.invalid>")  # Ana: 2
        write(repo, *entry("pitfall", "by-ana", "confirmed", "STAGE_01", ["src/a.py"]))
        git(repo, "add", "-A")
        git(repo, "commit", "-qm", "pitfall", "--author=Ana <ana@example.invalid>")
        write(repo, *entry("decision", "not-committed", "proposed", "STAGE_01", ["src/a.py"]))
        cls.graph = root / "graph"
        build(repo, cls.graph, importer="builtin")
        cls.db = Relate(cls.graph, read_only=True)
        cls.ctx = queries.context_for(cls.db, "who-repo", "src/a.py")

    @classmethod
    def tearDownClass(cls):
        cls.db.close()
        cls.tmp.cleanup()

    def test_people_by_commits(self):
        self.assertEqual([(p["name"], p["commits"]) for p in self.ctx["people"]], [("Ana", 2), ("Test", 1)])
        text = queries.format_context(self.ctx)
        self.assertIn("Who knows it (most commits on it):\n- Ana: 2 commits, latest ", text)
        self.assertNotIn("ana@example.invalid", text)   # names only, never an email

    def test_who_wrote_each_entry(self):
        by = {e["id"]: e["written_by"] for e in self.ctx["entries"]}
        self.assertEqual(by, {f"{M}-by-ana": "Ana", f"{M}-not-committed": None})  # not in a commit yet: no one
        text = queries.format_context(self.ctx)
        self.assertIn(f"[{M}-by-ana, written by Ana]", text)
        self.assertIn(f"[{M}-not-committed (proposed, not approved yet)]", text)


class ContradictionTests(unittest.TestCase):
    """Notes that still say what a decision replaced."""

    def warnings(self, notes: dict[str, str], new_status: str = "confirmed") -> list[str]:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "notes"
            repo.mkdir()
            git(repo, "init", "-q", "-b", "main")
            for path, text in [
                entry("stage", "stage-01", "open", "STAGE_01"),
                entry("decision", "one-stage", "confirmed", "STAGE_01",
                      body="Only one stage may be open per repository at any time.\n\nWhy: simple to follow."),
                entry("decision", "per-machine", new_status, "STAGE_01", (), f"{M}-one-stage",
                      body="Each machine may have its own open stage.\n\nWhy: two machines blocked each other."),
                *notes.items(),
            ]:
                write(repo, path, text)
            git(repo, "add", "-A")
            git(repo, "commit", "-qm", "notes")
            wl, issues = worklog.check(repo)
            self.assertEqual(wl.errors, [])
            return [f"{i.level} {i.entry}" for i in issues]

    def test_a_note_that_says_the_old_thing(self):
        text = "# Rules\n\n- Run the tests.\n- Only one stage may be open\n  per repository at a time.\n"
        self.assertEqual(self.warnings({"CLAUDE.md": text}), ["warning CLAUDE.md:4"])

    def test_notes_that_are_right(self):
        self.assertEqual(self.warnings({
            "AGENTS.md": "Each machine may have one open stage per repository.\n",
            "README.md": "Only one stage could be open per repository at any time before December.\n",
            "docs/a.md": "The repository has one open issue. A stage is a unit of work.\n",
            "docs/b.md": "```text\nOnly one stage may be open per repository at any time.\n```\n",
            "docs/stages/STAGE_01-x.md": "Only one stage may be open per repository at any time.\n",
        }), [])

    def test_a_proposal_replaces_nothing_yet(self):
        self.assertEqual(self.warnings({"CLAUDE.md": "Only one stage may be open per repository at any time.\n"},
                                       new_status="proposed"), [])


if __name__ == "__main__":
    unittest.main()
