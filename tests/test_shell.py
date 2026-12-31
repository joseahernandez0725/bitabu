"""Files changed by a shell command count on the board as edits do: stopped once before, held after."""
from __future__ import annotations

import subprocess
import tempfile
import unittest
from pathlib import Path

from bitabu import coord, hooks, shell
from test_build import git, write

A, B = "aaaa1111-session-a", "bbbb2222-session-b"


class ShellBase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = Path(self.tmp.name).resolve() / "s-repo"
        self.repo.mkdir()
        git(self.repo, "init", "-q", "-b", "main")
        write(self.repo, ".gitignore", "*.log\n")
        for f in ("src/job.py", "src/other.py", "docs/a b.md"):
            write(self.repo, f, "A = 1\n")
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-qm", "start")

    def tearDown(self):
        self.tmp.cleanup()

    def hook(self, event, session, command="", call="t1", file=""):
        tool = {"file_path": str(self.repo / file)} if file else {"command": command}
        return hooks.handle(event, {"session_id": session, "cwd": str(self.repo), "tool_use_id": call,
                                    "hook_event_name": "PostToolUse" if event.startswith("post") else "PreToolUse",
                                    "tool_input": tool})

    def run_as(self, session, command, call="t1", does=None):
        """What Claude Code does: the hook before, the command unless it was stopped, the hook after. `does`: Python
        in place of the command, so the tests do not need a POSIX shell."""
        before = self.hook("pre-shell", session, command, call)
        if before and "hookSpecificOutput" in before:
            return before, None
        does()
        return before, self.hook("post-shell", session, command, call)

    def held(self, session):
        return sorted(c["file"] for c in coord.mine(self.repo, session))


class Targets(ShellBase):
    def check(self, command, *files, whole=False):
        self.assertEqual((sorted(shell.targets(self.repo, self.repo, command)[0]),
                          shell.targets(self.repo, self.repo, command)[1]), (sorted(files), whole), command)

    def test_the_usual_ways_of_writing(self):
        self.check("sed -i 's/1/2/' src/job.py", "src/job.py")
        self.check("sed -i.bak -e s/1/2/ src/*.py", "src/job.py", "src/other.py")
        self.check("echo x > src/new.py", "src/new.py")
        self.check("echo x >> src/job.py 2>&1", "src/job.py")
        self.check("cat a | tee src/job.py", "src/job.py")
        self.check("cd src && sed -i s/1/2/ job.py", "src/job.py")
        self.check("rm 'docs/a b.md'", "docs/a b.md")
        self.check("mv src/job.py src/moved.py", "src/job.py", "src/moved.py")
        self.check("cp src/job.py docs", "docs/job.py")
        self.check("git checkout -- src/job.py", "src/job.py")
        self.check("cat > src/job.py <<'EOF'\nrm src/other.py\nEOF\n", "src/job.py")
        self.check("python3 - <<'E'\np='src/job.py'\nopen(p,'w').write('x')\nE", "src/job.py")
        self.check("python3 -c \"open('src/job.py','w')\"", "src/job.py")
        self.check("python3 -c \"\nimport os\nopen('src/job.py','w')\n\"", "src/job.py")
        self.check("# it's one line\nsed -i \\\n s/1/2/ src/job.py  # don't stop", "src/job.py")
        self.check("(cd src; echo 'a;b' >job.py)", "src/job.py")

    def test_reading_writes_nothing(self):
        for c in ("cat src/job.py", "grep -n '>' src/job.py", "sed -n 1,5p src/job.py", "ls 2>/dev/null", "git status",
                  "python3 -c \"print(open('src/job.py').read())\"", "git diff src/job.py | head", "echo 'a > src/job.py'",
                  "git restore --staged src/job.py", "grep \"a|b > c\" src/job.py", "echo a \\> src/job.py", "echo \"not closed", ""):
            self.check(c)

    def test_left_out(self):
        self.check("echo x > /tmp/out.txt")          # another place
        self.check("echo x > run.log")               # ignored by git
        self.check("echo x > .git/config")
        self.check("S=/tmp; echo x > $S/out.txt")    # not known before it runs

    def test_throwing_away_uncommitted_work(self):
        for c in ("git reset --hard", "git stash", "git clean -fd", "git checkout ."):
            self.check(c, whole=True)
        for c in ("git stash list", "git stash pop", "git clean -n", "git reset HEAD~1", "git checkout main"):
            self.check(c)


class Board(ShellBase):
    def test_a_command_holds_what_it_changed(self):
        self.run_as(A, "./generate", does=lambda: write(self.repo, "src/job.py", "A = 2\n"))   # names no file
        self.assertEqual(self.held(A), ["src/job.py"])
        out = self.hook("pre-edit", B, file="src/job.py")
        self.assertEqual(out["hookSpecificOutput"]["permissionDecision"], "deny")

    def test_new_deleted_and_ignored_files(self):
        def does():
            write(self.repo, "src/new.py", "x\n")
            write(self.repo, "run.log", "x\n")
            (self.repo / "src/other.py").unlink()
        self.run_as(A, "make", does=does)
        self.assertEqual(self.held(A), ["src/new.py", "src/other.py"])

    def test_a_command_on_a_held_file_is_stopped_once(self):
        self.hook("post-edit", A, file="src/job.py")
        command = "sed -i s/1/2/ src/job.py"
        before, _ = self.run_as(B, command)
        self.assertEqual(before["hookSpecificOutput"]["permissionDecision"], "deny")
        self.assertIn("nothing was run", before["hookSpecificOutput"]["permissionDecisionReason"])
        self.assertEqual((self.repo / "src/job.py").read_text(), "A = 1\n")
        before, after = self.run_as(B, command, "t2", lambda: write(self.repo, "src/job.py", "A = 2\n"))
        self.assertIn("edited after the warning", before["systemMessage"])
        self.assertIsNone(after)                      # already told

    def test_what_the_text_did_not_say_is_told_after(self):
        self.hook("post-edit", A, file="src/job.py")
        before, after = self.run_as(B, "./generate", does=lambda: write(self.repo, "src/job.py", "A = 2\n"))
        self.assertIsNone(before)
        self.assertIn("src/job.py (held by chat aaaa1111", after["hookSpecificOutput"]["additionalContext"])

    def test_a_free_file_leaves_no_warning_spent(self):
        self.run_as(B, "./generate", does=lambda: write(self.repo, "src/job.py", "A = 2\n"))
        coord.release(self.repo, B, ["src/job.py"])
        self.hook("post-edit", A, file="src/job.py")
        self.assertIn("hookSpecificOutput", self.hook("pre-edit", B, file="src/job.py"))

    def test_reading_and_committing_hold_nothing(self):
        write(self.repo, "src/job.py", "A = 2\n")     # the person's own change, from before
        self.run_as(A, "git commit -am x", does=lambda: git(self.repo, "commit", "-qam", "x"))
        self.run_as(A, "cat src/job.py", "t2", lambda: None)
        self.assertEqual(self.held(A), [])

    def test_the_other_chats_edit_meanwhile_is_not_this_ones(self):
        def does():
            write(self.repo, "src/job.py", "A = 2\n")
            self.hook("post-edit", A, file="src/job.py")
        _, after = self.run_as(B, "pytest", does=does)
        self.assertIsNone(after)
        self.assertEqual(self.held(B), [])

    def test_two_commands_at_once_count_only_what_they_name(self):
        self.hook("pre-shell", A, "sleep 60", "a1")
        self.run_as(B, "./x src/other.py", "b1", lambda: (write(self.repo, "src/job.py", "A = 2\n"),
                                                         write(self.repo, "src/other.py", "A = 2\n")))
        self.assertEqual(self.held(B), ["src/other.py"])

    def test_reset_hard_over_another_chats_work(self):
        write(self.repo, "src/other.py", "A = 2\n")
        self.assertIsNone(self.hook("pre-shell", B, "git reset --hard"))
        write(self.repo, "src/job.py", "A = 2\n")
        self.hook("post-edit", A, file="src/job.py")
        self.assertIn("src/job.py is held", self.hook("pre-shell", B, "git reset --hard", "t2")["hookSpecificOutput"]
                      ["permissionDecisionReason"])

    def test_the_command_is_never_written_down(self):
        self.hook("pre-shell", A, "TOKEN=s3cr3t ./deploy")
        kept = "".join(p.read_text() for p in (self.repo / ".git" / "bitabu").glob("*.json"))
        self.assertNotIn("s3cr3t", kept)
        self.hook("session-end", A)
        self.assertEqual((self.repo / ".git/bitabu/shell.json").read_text(), "{}")


if __name__ == "__main__":
    unittest.main()
