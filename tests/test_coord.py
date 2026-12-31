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

    def test_an_edit_over_newer_work_is_stopped_once(self):
        for s in (A, B):
            self.hook("session-start", s, self.repo)
        self.hook("post-read", B, self.repo, "src/job.py")
        self.hook("post-edit", A, self.repo, "src/job.py")
        self.hook("session-end", A, self.repo)                                 # A no longer holds it, its work is there
        out = self.hook("pre-edit", B, self.repo, "src/job.py")["hookSpecificOutput"]
        self.assertEqual(out["permissionDecision"], "deny")
        self.assertIn("chat aaaa1111", out["permissionDecisionReason"])
        self.assertIn("read the file again", out["permissionDecisionReason"])
        self.assertIsNone(self.hook("pre-edit", B, self.repo, "src/job.py"))   # once

    def test_no_lost_work_where_there_is_none(self):
        wt = Path(self.tmp.name) / "c-repo-chat2"
        git(self.repo, "worktree", "add", "-q", "-b", "chat2", str(wt))
        coord.saw(self.repo, B, ["src/job.py", "src/other.py"])
        coord.wrote(self.repo, A, ["src/job.py"])
        coord.saw(self.repo, B, ["src/job.py"])                                # read again after A's edit
        self.assertIsNone(coord.changed_since_read(self.repo, B, "src/job.py"))
        coord.wrote(self.repo, B, ["src/other.py"])
        write(self.repo, "src/other.py", "B = 1  # formatted\n")               # a formatter, not another chat
        self.assertIsNone(coord.changed_since_read(self.repo, B, "src/other.py"))
        coord.wrote(wt, A, ["src/other.py"])                                   # the same path in another checkout
        self.assertIsNone(coord.changed_since_read(self.repo, B, "src/other.py"))
        coord.wrote(self.repo, A, ["src/new.py"])                              # B never read it
        self.assertIsNone(coord.changed_since_read(self.repo, B, "src/new.py"))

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

    def test_a_folder_covers_the_files_under_it(self):
        write(self.repo, "src/deep/x.py", "X = 1\n")
        coord.claim(self.repo, A, "new package", ["core/", "src/deep"])        # core/ does not exist yet
        self.assertEqual([c["file"] for c in coord.mine(self.repo, A)], ["core/", "src/deep/"])
        self.assertEqual(coord.holders(self.repo, "core/new.ts", B)[0]["task"], "new package")
        self.assertEqual(coord.holders(self.repo, "core.py", B), [])
        self.assertEqual(coord.outside_routes(self.repo, A, "src/deep/y.py"), [])
        self.assertEqual(coord.outside_routes(self.repo, A, "src/job.py"), ["new package"])
        coord.claim(self.repo, A, coord.EDIT_LEASE, ["core/new.ts"])            # held already: no second claim
        self.assertEqual(len(coord.mine(self.repo, A)), 2)
        self.assertEqual(len(coord.claim(self.repo, B, "other", ["core/new.ts"])), 1)
        self.assertEqual(len(coord.claim(self.repo, "cccc3333", "all of it", ["src/"])), 1)
        self.assertEqual(coord.release(self.repo, A, ["src/deep"]), 1)
        coord.claim(self.repo, A, "later", ["app"])                              # a folder to come, without its /
        self.assertEqual(coord.holders(self.repo, "app/a.ts", B)[0]["task"], "later")
        write(self.repo, "app/a.ts", "a\n")
        self.assertEqual(coord.release(self.repo, A, ["app/"]), 1)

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

    def test_live_claims_leave_out_silent_ended_and_own_chats(self):
        coord.claim(self.repo, A, "weekly job", ["src/job.py"])
        coord.claim(self.repo, B, "other work", ["src/other.py"])
        coord.claim(self.repo, "cccc3333-silent", "old work", ["src/old.py"])
        coord.claim(self.repo, "dddd4444-gone", "done work", ["src/done.py"])
        coord.end(self.repo, "dddd4444-gone")
        path = coord.store_path(self.repo)
        data = json.loads(path.read_text(encoding="utf-8"))
        data["sessions"]["cccc3333-silent"]["seen"] -= coord.STALE_AFTER + 60
        path.write_text(json.dumps(data), encoding="utf-8")
        live = coord.live_claims(self.repo, exclude=B)
        self.assertEqual([(c["file"], c["task"]) for c in live], [("src/job.py", "weekly job")])
        self.assertEqual(live[0]["who"], coord.label(coord.load(self.repo), A))      # the board's own name for it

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
        self.assertEqual([e.get("matcher") for e in pre], ["Bash", hooks.EDIT_TOOLS, hooks.SHELL_TOOL])
        self.assertEqual(pre[1]["hooks"][0]["command"], "bitabu hook pre-edit")
        self.assertEqual(set(data["hooks"]), {"SessionStart", "PreToolUse", "PostToolUse", "PostToolUseFailure", "SessionEnd"})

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

    def test_codex_patch_names_its_files(self):
        patch = ("*** Begin Patch\n*** Update File: src/job.py\n@@\n-A = 1\n+A = 2\n"
                 "*** Add File: src/new.py\n+N = 1\n*** Update File: src/other.py\n*** Move to: src/moved.py\n"
                 "*** End Patch\n")
        self.assertEqual(hooks.target_files({"tool_input": {"command": patch}}),
                         ["src/job.py", "src/new.py", "src/other.py", "src/moved.py"])
        self.assertEqual(hooks.target_files({"tool_input": {"command": ["apply_patch", patch]}})[0], "src/job.py")
        self.assertEqual(hooks.target_files({"tool_input": {"file_path": "src/job.py"}}), ["src/job.py"])  # Gemini too
        self.assertEqual(hooks.target_files({"tool_input": {"command": "ls"}}), [])

    def test_codex_chat_and_claude_chat(self):
        def patch(*files: str) -> dict:
            body = "".join(f"*** Update File: {f}\n@@\n-x\n+y\n" for f in files)
            return {"session_id": B, "cwd": str(self.repo), "tool_name": "apply_patch",
                    "tool_input": {"command": f"*** Begin Patch\n{body}*** End Patch\n"}}
        self.hook("post-edit", A, self.repo, "src/job.py")                   # a Claude Code chat holds it
        stop = hooks.handle("pre-edit", patch("src/other.py", "src/job.py"))  # one patch, two files
        self.assertEqual(stop["hookSpecificOutput"]["permissionDecision"], "deny")
        self.assertIn("src/job.py is held by chat aaaa1111", stop["hookSpecificOutput"]["permissionDecisionReason"])
        self.assertIn("edited after the warning", hooks.handle("pre-edit", patch("src/other.py", "src/job.py"))
                      ["systemMessage"])
        hooks.handle("post-edit", patch("src/other.py", "src/job.py"))
        held = {(c["session"], c["file"]) for c in coord.board(self.repo).claims}
        self.assertEqual(held, {(A, "src/job.py"), (B, "src/job.py"), (B, "src/other.py")})

    def test_gemini_reply_shape(self):
        self.hook("post-edit", A, self.repo, "src/job.py")
        start = hooks.for_agent(self.hook("session-start", B, self.repo), "gemini")
        self.assertIn(f"this chat is session {B}", start["hookSpecificOutput"]["additionalContext"])
        payload = {"session_id": B, "cwd": str(self.repo), "tool_name": "replace",
                   "tool_input": {"file_path": str(self.repo / "src/job.py"), "old_string": "1", "new_string": "2"}}
        stop = hooks.for_agent(hooks.handle("pre-edit", payload), "gemini")
        self.assertEqual(stop["decision"], "deny")                           # Gemini's own words
        self.assertIn("make the same edit again", stop["reason"])
        self.assertIn("held by chat aaaa1111", stop["systemMessage"])
        self.assertNotIn("hookSpecificOutput", stop)
        again = hooks.for_agent(hooks.handle("pre-edit", payload), "gemini")
        self.assertEqual(set(again), {"systemMessage"})
        self.assertIsNone(hooks.for_agent(None, "gemini"))
        claude = hooks.for_agent({"hookSpecificOutput": {"permissionDecision": "deny"}}, "codex")
        self.assertEqual(claude, {"hookSpecificOutput": {"permissionDecision": "deny"}})   # Codex reads Claude's shape

    def test_install_for_each_agent(self):
        gemini = self.repo / ".gemini" / "settings.json"
        gemini.parent.mkdir()
        gemini.write_text(json.dumps({"mcpServers": {"x": {"command": "x"}}}), encoding="utf-8")
        for _ in range(2):
            self.assertEqual(hooks.install(self.repo, '"/v/bin/bitabu"', "gemini"), gemini)
        data = json.loads(gemini.read_text(encoding="utf-8"))
        self.assertEqual(data["mcpServers"], {"x": {"command": "x"}})
        self.assertEqual(set(data["hooks"]), {"SessionStart", "BeforeTool", "AfterTool", "SessionEnd"})
        before = data["hooks"]["BeforeTool"]
        self.assertEqual(len(before), 1)
        self.assertEqual(before[0]["matcher"], "write_file|replace")
        self.assertEqual(before[0]["hooks"][0], {"name": "bitabu-pre-edit", "type": "command", "timeout": 10000,
                                                 "command": '"/v/bin/bitabu" hook pre-edit --agent gemini'})
        codex = hooks.install(self.repo, "bitabu", "codex")
        self.assertEqual(codex, self.repo / ".codex" / "hooks.json")
        data = json.loads(codex.read_text(encoding="utf-8"))["hooks"]
        self.assertEqual(set(data), {"SessionStart", "PreToolUse", "PostToolUse", "SessionEnd"})
        self.assertEqual(data["SessionEnd"][0]["hooks"][0]["timeout"], 3)    # Codex: 1 s by default, at most 3 s
        self.assertEqual(data["PreToolUse"][0]["hooks"][0]["command"], "bitabu hook pre-edit --agent codex")
        self.assertEqual(hooks.mcp_line("bitabu", "codex"), "codex mcp add bitabu -- bitabu mcp")
        self.assertEqual(hooks.mcp_line("bitabu", "gemini"), "gemini mcp add bitabu bitabu mcp")

    def entry(self, type_: str, topic: str, text: str, affects: list[str], supersedes: str = "",
              status: str = "confirmed") -> str:
        id_ = f"2026-01-01-test-{topic}"
        body = "\n".join(f"  - {a}" for a in affects)
        write(self.repo, f".worklog/{type_}s/{id_}.md",
              f"---\ntype: {type_}\nid: {id_}\nstatus: {status}\nstage: STAGE_01\naffects:\n{body}\n"
              f"supersedes: {supersedes}\n---\n{text}\n")
        return id_

    def deny(self, reply: dict | None) -> str:
        self.assertIsNotNone(reply)
        out = reply["hookSpecificOutput"]
        self.assertEqual(out["permissionDecision"], "deny")
        return out["permissionDecisionReason"]

    def test_pitfall_in_force_stops_the_first_edit(self):
        self.entry("pitfall", "round", "Never round before tax: add tax, then round once.", ["src/job.py"])
        self.entry("decision", "cents", "Amounts are stored in integer cents.", ["src/job.py"], status="proposed")
        reason = self.deny(self.hook("pre-edit", A, self.repo, "src/job.py"))
        self.assertIn("before editing src/job.py, read what is in force on it:", reason)
        self.assertIn("- [pitfall] Never round before tax: add tax, then round once.", reason)
        self.assertIn("- [decision, proposed] Amounts are stored in integer cents.", reason)
        self.assertLess(reason.index("[pitfall]"), reason.index("[decision"))            # pitfalls first
        self.assertIn("Make the edit again to continue", reason)
        self.assertIsNone(self.hook("pre-edit", A, self.repo, "src/job.py"))             # once per chat and file
        self.assertIn("Never round", self.deny(self.hook("pre-edit", B, self.repo, "src/job.py")))  # another chat
        self.assertIsNone(self.hook("pre-edit", A, self.repo, "src/other.py"))           # nothing in force there

    def test_shown_for_the_whole_chat(self):
        self.entry("pitfall", "round", "Never round before tax.", ["src/job.py"])
        self.deny(self.hook("pre-edit", A, self.repo, "src/job.py"))
        path = coord.store_path(self.repo)
        data = json.loads(path.read_text(encoding="utf-8"))
        data["acks"] = {k: t - coord.ACK_WINDOW - 60 for k, t in data.get("acks", {}).items()}
        path.write_text(json.dumps(data), encoding="utf-8")                              # 10 minutes later
        self.assertIsNone(self.hook("pre-edit", A, self.repo, "src/job.py"))

    def test_superseded_entry_does_not_stop(self):
        old = self.entry("pitfall", "old", "Round each line.", ["src/job.py"])
        self.entry("decision", "new", "Round once, at the end.", ["src/other.py"], supersedes=old)
        self.assertIsNone(self.hook("pre-edit", A, self.repo, "src/job.py"))

    def test_entry_follows_a_renamed_file(self):
        self.entry("pitfall", "round", "Never round before tax.", ["src/job.py"])
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-qm", "pitfall")
        git(self.repo, "mv", "src/job.py", "src/billing.py")
        git(self.repo, "commit", "-qm", "rename")
        self.assertIn("before editing src/billing.py", self.deny(self.hook("pre-edit", A, self.repo, "src/billing.py")))

    def test_held_and_in_force_stop_once_with_both_reasons(self):
        self.entry("pitfall", "round", "Never round before tax.", ["src/job.py"])
        self.hook("post-edit", A, self.repo, "src/job.py")
        reply = self.hook("pre-edit", B, self.repo, "src/job.py")
        reason = self.deny(reply)
        self.assertIn("src/job.py is held by chat aaaa1111", reason)
        self.assertIn("[pitfall] Never round before tax.", reason)
        self.assertIn("held by chat aaaa1111", reply["systemMessage"])
        self.assertIn("1 pitfall entry in force", reply["systemMessage"])
        again = self.hook("pre-edit", B, self.repo, "src/job.py")                        # one stop for both
        self.assertNotIn("hookSpecificOutput", again)

    def test_in_force_in_gemini_and_codex_words(self):
        self.entry("pitfall", "round", "Never round before tax.", ["src/job.py"])
        gemini = hooks.for_agent(hooks.handle("pre-edit", {
            "session_id": A, "cwd": str(self.repo), "tool_name": "replace",
            "tool_input": {"file_path": str(self.repo / "src/job.py")}}), "gemini")
        self.assertEqual(gemini["decision"], "deny")
        self.assertIn("[pitfall] Never round before tax.", gemini["reason"])
        codex = hooks.for_agent(hooks.handle("pre-edit", {
            "session_id": B, "cwd": str(self.repo), "tool_name": "apply_patch",
            "tool_input": {"command": "*** Begin Patch\n*** Update File: src/job.py\n@@\n-A = 1\n+A = 2\n*** End Patch\n"}}),
            "codex")
        self.assertIn("[pitfall] Never round before tax.", self.deny(codex))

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
