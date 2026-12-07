"""Pillar 3: two chats in the same repository (also in separate worktrees) see each other."""
from __future__ import annotations

import io
import json
import os
import subprocess
import sys
import tempfile
import threading
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

from bitabu import coord, hooks
from bitabu.cli import main
from bitabu.mcp_server import Server
from test_build import git, write

A, B = "aaaa1111-session-a", "bbbb2222-session-b"


class CoordTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = Path(self.tmp.name) / "c-repo"
        self.repo.mkdir()
        git(self.repo, "init", "-q", "-b", "main")
        write(self.repo, "src/job.py", "A = 1\n")
        write(self.repo, "src/other.py", "B = 1\n")
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-qm", "start")

    def tearDown(self):
        self.tmp.cleanup()

    def hook(self, event: str, session: str, cwd: Path, file: str = "") -> dict | None:
        payload = {"session_id": session, "cwd": str(cwd), "hook_event_name": event}
        if file:
            payload["tool_input"] = {"file_path": str(cwd / file)}
        return hooks.handle(event, payload)

    def test_two_chats_same_folder(self):
        first = self.hook("session-start", A, self.repo)
        self.assertIn(f"this chat is session {A}", first["hookSpecificOutput"]["additionalContext"])
        self.hook("session-start", B, self.repo)
        self.assertIsNone(self.hook("pre-edit", A, self.repo, "src/job.py"))   # nobody holds it
        self.hook("post-edit", A, self.repo, "src/job.py")                     # A now holds it
        self.assertIsNone(self.hook("pre-edit", A, self.repo, "src/job.py"))   # its own file: no warning
        warn = self.hook("pre-edit", B, self.repo, "src/job.py")
        out = warn["hookSpecificOutput"]
        self.assertEqual(out["permissionDecision"], "deny")                    # stopped once, told why
        self.assertIn("src/job.py is held by chat aaaa1111", out["permissionDecisionReason"])
        self.assertIn("editing it", out["permissionDecisionReason"])
        self.assertIn("make the same edit again", out["permissionDecisionReason"])
        self.assertIn("held by chat aaaa1111", warn["systemMessage"])          # the person sees it too
        again = self.hook("pre-edit", B, self.repo, "src/job.py")              # a warning, not a lock
        self.assertNotIn("hookSpecificOutput", again)
        self.assertIn("edited after the warning", again["systemMessage"])
        self.assertIsNone(self.hook("pre-edit", B, self.repo, "src/other.py"))
        self.hook("session-end", A, self.repo)
        self.assertIsNone(self.hook("pre-edit", B, self.repo, "src/job.py"))   # released when A closed

    def test_worktrees_share_the_board(self):
        wt = Path(self.tmp.name) / "c-repo-chat2"
        git(self.repo, "worktree", "add", "-q", "-b", "chat2", str(wt))
        self.assertEqual(coord.store_path(self.repo), coord.store_path(wt))
        self.hook("session-start", A, self.repo)
        conflicts = coord.claim(self.repo, A, "reminder on Tuesday", ["src/job.py"])
        self.assertEqual(conflicts, [])
        start_b = self.hook("session-start", B, wt)["hookSpecificOutput"]["additionalContext"]
        self.assertIn("reminder on Tuesday: src/job.py", start_b)             # B learns what A is doing
        warn = self.hook("pre-edit", B, wt, "src/job.py")
        self.assertIn("task: reminder on Tuesday", warn["hookSpecificOutput"]["permissionDecisionReason"])
        clash = coord.claim(wt, B, "quiet hours", ["src/job.py", "src/other.py"])
        self.assertEqual([c["session"] for c in clash], [A])

    def test_named_task_wins_over_editing_lease(self):
        coord.claim(self.repo, A, coord.EDIT_LEASE, ["src/job.py"])
        coord.claim(self.repo, A, "weekly job", ["src/job.py"])
        coord.claim(self.repo, A, coord.EDIT_LEASE, ["src/job.py"])
        held = coord.board(self.repo).claims
        self.assertEqual([(c["file"], c["task"]) for c in held], [("src/job.py", "weekly job")])

    def test_silent_session_stops_holding(self):
        coord.claim(self.repo, A, "old work", ["src/job.py"])
        path = coord.store_path(self.repo)
        data = json.loads(path.read_text(encoding="utf-8"))
        data["sessions"][A]["seen"] -= coord.STALE_AFTER + 60
        path.write_text(json.dumps(data), encoding="utf-8")
        self.assertEqual(coord.holders(self.repo, "src/job.py", B), [])
        self.assertEqual(coord.board(self.repo).sessions, [])

    def test_quiet_chat_is_pointed_out(self):
        coord.claim(self.repo, A, "old work", ["src/job.py"])
        coord.start(self.repo, B)
        path = coord.store_path(self.repo)
        data = json.loads(path.read_text(encoding="utf-8"))
        for s in (A, B):
            data["sessions"][s]["seen"] -= coord.QUIET_AFTER + 60
        path.write_text(json.dumps(data), encoding="utf-8")
        board = coord.format_board(coord.board(self.repo))
        self.assertIn("aaaa1111 on", board)
        self.assertIn("quiet for 11 min and still holds its files", board)
        self.assertEqual(board.count("quiet for"), 1)                      # B holds nothing: not pointed out
        self.assertEqual(coord.holders(self.repo, "src/job.py", B)[0]["session"], A)   # still held until 30 min

    def test_parallel_hooks_lose_nothing(self):
        files = [f"src/f{i}.py" for i in range(20)]
        threads = [threading.Thread(target=coord.claim, args=(self.repo, f"s{i}", "t", [f]))
                   for i, f in enumerate(files)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        self.assertEqual(sorted(c["file"] for c in coord.load(self.repo)["claims"]), sorted(files))

    def test_outside_files_and_missing_session_are_ignored(self):
        self.assertIsNone(hooks.handle("pre-edit", {"cwd": str(self.repo), "tool_input": {"file_path": "x"}}))
        coord.claim(self.repo, A, "t", ["src/job.py"])
        outside = Path(self.tmp.name) / "elsewhere.py"
        self.assertIsNone(hooks.handle("pre-edit", {"session_id": B, "cwd": str(self.repo),
                                                    "tool_input": {"file_path": str(outside)}}))

    def test_install_keeps_other_settings(self):
        settings = self.repo / ".claude" / "settings.local.json"
        settings.parent.mkdir()
        settings.write_text(json.dumps({"permissions": {"allow": ["Bash(ls)"]},
                                        "hooks": {"PreToolUse": [{"matcher": "Bash", "hooks": [
                                            {"type": "command", "command": "echo mine"}]}]}}), encoding="utf-8")
        for _ in range(2):  # installing twice does not duplicate
            hooks.install_claude_code(self.repo, "bitabu")
        data = json.loads(settings.read_text(encoding="utf-8"))
        self.assertEqual(data["permissions"], {"allow": ["Bash(ls)"]})
        pre = data["hooks"]["PreToolUse"]
        self.assertEqual([e.get("matcher") for e in pre], ["Bash", hooks.EDIT_TOOLS])
        self.assertEqual(pre[1]["hooks"][0]["command"], "bitabu hook pre-edit")
        self.assertEqual(set(data["hooks"]), {"SessionStart", "PreToolUse", "PostToolUse", "SessionEnd"})

    def test_install_replaces_its_entries_whatever_the_path(self):
        hooks.install_claude_code(self.repo, '"C:/venv/Scripts/bitabu.exe"')
        hooks.install_claude_code(self.repo, "bitabu")
        data = json.loads((self.repo / ".claude" / "settings.local.json").read_text(encoding="utf-8"))["hooks"]
        self.assertEqual([h["hooks"][0]["command"] for h in data["SessionStart"]], ["bitabu hook session-start"])

    def test_install_writes_the_full_path_from_an_active_venv(self):
        # activated in this shell, the bare name finds the venv; a chat started later would not (found on Linux)
        venv = Path(self.tmp.name) / "venv"
        program = venv / ("Scripts" if os.name == "nt" else "bin") / "bitabu"
        write(venv, program.relative_to(venv).as_posix(), "")
        elsewhere = Path(self.tmp.name) / "local-bin" / "bitabu"
        write(elsewhere.parent.parent, "local-bin/bitabu", "")
        with mock.patch.object(sys, "argv", [str(program)]), mock.patch.object(sys, "prefix", str(venv)), \
                mock.patch.object(sys, "base_prefix", str(Path(self.tmp.name) / "base")):
            with mock.patch.object(hooks.shutil, "which", return_value=str(program)):
                self.assertEqual(hooks.self_command(), '"' + program.resolve().as_posix() + '"')
            with mock.patch.object(sys, "argv", [str(elsewhere)]), \
                    mock.patch.object(hooks.shutil, "which", return_value=str(elsewhere)):
                self.assertEqual(hooks.self_command(), "bitabu")   # on PATH outside the venv (pipx): bare name

    def test_cli_release_without_files_leaves_the_board(self):
        def run(*args: str) -> str:
            out = io.StringIO()
            with redirect_stdout(out):
                self.assertEqual(main(["--repo", str(self.repo), *args]), 0)
            return out.getvalue()
        run("claim", "--session", "cli-test", "Receipts", "src/job.py", "src/other.py")
        self.assertIn("released 1 claim of cli-test\n", run("release", "--session", "cli-test", "src/other.py"))
        self.assertIn("cli-test", run("claims"))                              # one file released: still working
        self.assertIn("released 1 claim of cli-test; it left the board", run("release", "--session", "cli-test"))
        self.assertIn("No other chat is working", run("claims"))
        coord.end(self.repo, "cli-test")
        data = json.loads(coord.store_path(self.repo).read_text(encoding="utf-8"))
        data["sessions"]["cli-test"]["started"] -= 3600
        coord.store_path(self.repo).write_text(json.dumps(data), encoding="utf-8")
        run("claim", "--session", "cli-test", "Receipts", "src/job.py")
        self.assertIn("cli-test on", run("claims"))
        self.assertIn("started just now", run("claims"))                      # back as a new session

    def test_hook_reads_utf8_in_a_path_with_accents(self):
        # the agent sends UTF-8; a Windows pipe would otherwise be decoded in the ANSI code page
        repo = Path(self.tmp.name) / "José Ñandú"
        repo.mkdir()
        git(repo, "init", "-q", "-b", "main")
        payload = json.dumps({"session_id": A, "cwd": str(repo)}, ensure_ascii=False).encode("utf-8")
        code = "import sys; from bitabu.cli import main; sys.exit(main(['hook', 'session-start']))"
        env = {k: v for k, v in os.environ.items() if k not in ("PYTHONUTF8", "PYTHONIOENCODING")}
        out = subprocess.run([sys.executable, "-c", code], input=payload, capture_output=True, env=env)
        self.assertEqual(out.returncode, 0)
        self.assertIn(f"this chat is session {A}", json.loads(out.stdout)["hookSpecificOutput"]["additionalContext"])

    def test_mcp_tools(self):
        server = Server(self.repo, Path(self.tmp.name) / "no-graph")
        server.call("claim", {"session": A, "task": "weekly job", "files": ["src/job.py"]})
        text = server.call("claim", {"session": B, "task": "night rule", "files": ["./src/job.py"]})
        self.assertIn("WARNING: src/job.py is held by chat aaaa1111", text)
        board = server.call("claims", {"session": B})
        self.assertIn("weekly job: src/job.py", board)
        self.assertIn("2 active chats", board)
        self.assertIn("Released 1 claim of", server.call("release", {"session": A}))
        self.assertIn("used mcp-", server.call("claim", {"task": "x", "files": ["src/other.py"]}))


if __name__ == "__main__":
    unittest.main()
