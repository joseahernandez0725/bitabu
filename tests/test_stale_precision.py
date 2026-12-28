"""stale: comments and renames, the exit code for CI, and whatif, on a tiny invented repo made by the test."""
from __future__ import annotations

import contextlib
import io
import json
import shutil
import tempfile
import unittest
from pathlib import Path

from bitabu import queries, whatif
from bitabu.build import build, default_graph
from bitabu.cli import main
from bitabu.relate_client import Relate
from test_build import git, write

TASKS = """\
# Implementation Plan

- [ ] 1. Comments in `src/comments.py`
- [ ] 2. Moved, then changed: `src/moved.py`
- [ ] 3. Only moved: `src/still.py`
- [ ] 4. Not changed yet: `src/quiet.py`
"""
BODY = "def job(a, b):\n    total = a + b\n    return total\n\n\ndef other():\n    return 'other'\n"


def run(*args: str) -> tuple[int, str]:
    out = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
        code = main(list(args))
    return code, out.getvalue()


class StaleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.repo = repo = Path(cls.tmp.name) / "precise"
        repo.mkdir()
        git(repo, "init", "-q", "-b", "main")
        cls.commit("spec", {"specs/s/requirements.md": "# Requirements\n", "specs/s/tasks.md": TASKS})
        tasks = TASKS
        for n, name in enumerate(("comments", "moved", "still", "quiet"), 1):
            tasks = tasks.replace(f"- [ ] {n}.", f"- [x] {n}.")
            cls.commit(f"task {n}", {"specs/s/tasks.md": tasks, f"src/{name}.py": BODY.replace("job", name)})
        cls.commit("guide", {"docs/guide.md": "# Guide\n\nSee `src/quiet.py`.\n"})
        cls.commit("explain", {"src/comments.py": "# adds them\n" + BODY.replace("job", "comments")})
        for name in ("moved", "still"):
            (repo / "lib").mkdir(exist_ok=True)
            git(repo, "mv", f"src/{name}.py", f"lib/{name}.py")
        git(repo, "commit", "-qm", "move them")
        cls.commit("change after the move", {"lib/moved.py": BODY.replace("job", "moved").replace("a + b", "a - b")})
        build(repo, default_graph(repo), importer="builtin")
        with Relate(default_graph(repo), read_only=True) as db:
            cls.rows = {r["task"]: r for r in queries.stale_tasks(db)}

    @classmethod
    def commit(cls, message: str, files: dict[str, str]) -> None:
        for rel, text in files.items():
            write(cls.repo, rel, text)
        git(cls.repo, "add", "-A")
        git(cls.repo, "commit", "-qm", message)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def tearDown(self):
        git(self.repo, "reset", "-q", "--hard")
        git(self.repo, "clean", "-qfd", "-e", ".bitabu")

    def test_which_are_stale(self):
        self.assertEqual(sorted(self.rows), ["s/1", "s/2"])                   # a file only moved is not

    def test_a_comment_is_the_least_serious(self):
        self.assertEqual(queries.task_group(self.rows["s/1"]), 3)

    def test_a_moved_file_is_followed_and_judged(self):
        (f,) = self.rows["s/2"]["files"]
        self.assertEqual((f["own_lines"], f["own_changed"]), (7, 1))
        self.assertEqual([c["subject"] for c in f["changes"]], ["change after the move"])
        self.assertIn("src/moved.py (now lib/moved.py): changed in", queries.format_stale_tasks([self.rows["s/2"]]))

    def test_gate(self):
        self.assertEqual(run("--repo", str(self.repo), "stale", "--gate")[0], 2)
        self.assertEqual(run("--repo", str(self.repo), "stale")[0], 0)        # without it, as before
        self.assertFalse(queries.gate([self.rows["s/1"]]))                    # only a comment
        self.assertFalse(queries.gate([]))
        self.assertEqual(run("--repo", str(self.repo), "stale", "--docs", "--gate")[0], 0)
        self.assertEqual(run("--repo", str(self.repo), "--graph", str(self.repo / "none"), "stale", "--gate")[0], 1)
        self.assertEqual(run("--repo", str(self.repo), "stale", "--gate", "--rerun")[0], 1)

    def ask(self, files: list[str] | None = None) -> dict:
        return whatif.whatif(self.repo, default_graph(self.repo), files)

    def test_whatif_before_the_commit(self):
        before = self.saved()
        write(self.repo, "src/quiet.py", BODY)
        write(self.repo, "src/new.py", "N = 1\n")
        r = self.ask()
        self.assertEqual(r["files"], ["src/new.py", "src/quiet.py"])
        self.assertEqual([(t["task"], t["files"]) for t in r["tasks"]], [("s/4", ["src/quiet.py"])])
        self.assertEqual([d["doc"] for d in r["docs"]], ["docs/guide.md"])
        self.assertEqual((r["unknown"], r["graph_behind"]), (["src/new.py"], False))
        self.assertIn("s/4 — Not changed yet", whatif.format_whatif(r))
        self.assertEqual(self.saved(), before)                                # the graph was not written

    def saved(self) -> list[str]:
        with Relate(default_graph(self.repo), read_only=True) as db:
            return sorted(json.dumps(r, sort_keys=True) for r in db.read(
                "MATCH (a) OPTIONAL MATCH (a)-[r]->(b) RETURN labels(a) AS l, properties(a) AS a, type(r) AS t, "
                "properties(r) AS r, properties(b) AS b"))

    def test_whatif_agrees_with_the_commit(self):
        """What it says before the commit is what `stale` says after it, on a copy of the repository."""
        with tempfile.TemporaryDirectory() as tmp:
            copy = Path(tmp) / "precise"
            shutil.copytree(self.repo, copy)
            write(copy, "src/quiet.py", BODY)
            write(copy, "lib/still.py", BODY)
            said = {t["task"] for t in whatif.whatif(copy, default_graph(copy))["tasks"]}
            git(copy, "add", "-A")
            git(copy, "commit", "-qm", "both")
            build(copy, default_graph(copy), importer="builtin")
            with Relate(default_graph(copy), read_only=True) as db:
                now = {r["task"] for r in queries.stale_tasks(db)}
        self.assertEqual(said, {"s/3", "s/4"})
        self.assertEqual(now, set(self.rows) | said)

    def test_whatif_the_spec_and_the_doc_are_revised_too(self):
        write(self.repo, "src/quiet.py", BODY)
        write(self.repo, "docs/guide.md", "# Guide\n\nSee `src/quiet.py`, changed.\n")
        tasks = (self.repo / "specs/s/tasks.md").read_text(encoding="utf-8")
        write(self.repo, "specs/s/tasks.md", tasks.replace("Not changed yet", "Changed").replace("Moved, then", "Moved and"))
        r = self.ask()
        self.assertEqual((r["tasks"], r["docs"]), ([], []))
        self.assertEqual(r["settled"], ["s/2"])

    def test_whatif_named_files_and_nothing_changed(self):
        self.assertIn("Nothing is changed", whatif.format_whatif(self.ask()))
        self.assertEqual([t["task"] for t in self.ask(["./src/quiet.py"])["tasks"]], ["s/4"])
        self.assertEqual(self.ask(["lib/moved.py"])["already"], ["s/2"])


class ImpactTests(unittest.TestCase):
    def test_two_steps_away(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "chain"
            repo.mkdir()
            git(repo, "init", "-q", "-b", "main")
            for i in range(2):
                for pair in (("a.py", "b.py"), ("b.py", "c.py"), ("c.py", "d.py"), ("a.py", "notes.md"), ("notes.md", "z.py")):
                    for f in pair:
                        write(repo, f, f"{pair} {i}\n")
                    git(repo, "add", "-A")
                    git(repo, "commit", "-qm", " ".join(pair))
            build(repo, default_graph(repo), importer="builtin")
            with Relate(default_graph(repo), read_only=True) as db:
                two, three = queries.impact(db, "chain", "a.py"), queries.impact(db, "chain", "a.py", hops=3)
                none = queries.impact(db, "chain", "nope.py")
        self.assertEqual([r["file"] for r in two["direct"]], ["b.py"])
        self.assertEqual([(r["file"], r["way"]) for r in two["further"]], [("c.py", ["a.py", "b.py", "c.py"])])
        self.assertEqual([r["file"] for r in three["further"]], ["c.py", "d.py"])   # never through a doc
        self.assertIn("c.py (2x), through b.py", queries.format_impact(two))
        self.assertIn("not in the graph", queries.format_impact(none))


if __name__ == "__main__":
    unittest.main()
