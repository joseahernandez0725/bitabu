"""The Claude Code plugin: its files match the code, and it acts only in repositories that use BitaBu."""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from bitabu import hooks
from test_build import git, write

ROOT = Path(__file__).resolve().parents[1]
A = "aaaa1111-session-a"


class PluginFiles(unittest.TestCase):
    def test_hooks_file_is_the_code(self):
        data = json.loads((ROOT / "hooks" / "hooks.json").read_text(encoding="utf-8"))
        self.assertEqual(data, {"hooks": hooks.agent_hooks(hooks.PLUGIN_COMMAND)})

    def test_manifests(self):
        plugin = json.loads((ROOT / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))
        self.assertEqual(plugin["name"], "bitabu")
        from bitabu import __version__
        self.assertEqual(plugin["version"], __version__)
        server = plugin["mcpServers"]["bitabu"]
        self.assertEqual(server["args"], ["${CLAUDE_PLUGIN_ROOT}/bin/bitabu", "--repo", "${CLAUDE_PROJECT_DIR}", "mcp"])
        market = json.loads((ROOT / ".claude-plugin" / "marketplace.json").read_text(encoding="utf-8"))
        self.assertEqual([(p["name"], p["source"]) for p in market["plugins"]], [("bitabu", "./")])
        self.assertFalse((ROOT / ".mcp.json").exists())     # a root .mcp.json is also this repository's own config
        for skill in ("board", "take", "verify", "stale"):
            text = (ROOT / "skills" / skill / "SKILL.md").read_text(encoding="utf-8")
            self.assertTrue(text.startswith(f"---\nname: {skill}\ndescription: "), skill)


class PluginMode(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = Path(self.tmp.name) / "p-repo"
        self.repo.mkdir()
        git(self.repo, "init", "-q", "-b", "main")
        write(self.repo, "src/job.py", "A = 1\n")
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-qm", "start")
        self.env = mock.patch.dict(os.environ, {"BITABU_PLUGIN": "1"})
        self.env.start()

    def tearDown(self):
        self.env.stop()
        self.tmp.cleanup()

    def start(self) -> dict | None:
        return hooks.handle("session-start", {"session_id": A, "cwd": str(self.repo)})

    def test_stays_out_of_a_repository_without_bitabu(self):
        self.assertIsNone(self.start())
        self.assertFalse((self.repo / ".git" / "bitabu").exists())         # not even a board

    def test_acts_in_a_repository_with_a_log(self):
        (self.repo / ".worklog").mkdir()
        with mock.patch.object(hooks, "relate_missing", return_value=""):
            text = self.start()["hookSpecificOutput"]["additionalContext"]
        self.assertIn(f"this chat is session {A}", text)
        self.assertIn(f"bitabu claim <task> --session {A}", text)           # the shell, when MCP is missing

    def test_quiet_when_the_repository_installed_its_own_hooks(self):
        (self.repo / ".worklog").mkdir()
        hooks.install(self.repo, '"/v/bin/bitabu"')
        self.assertIsNone(self.start())                                    # or every hook would run twice

    def test_says_when_relate_is_missing(self):
        (self.repo / ".bitabu").mkdir()
        with mock.patch("bitabu.relate_client.find_relate", side_effect=RuntimeError("no relate")):
            reply = self.start()
        self.assertIn("https://relatedb.ai/", reply["systemMessage"])
        self.assertIn("board of chats works without it", reply["hookSpecificOutput"]["additionalContext"])


@unittest.skipUnless(shutil.which("sh"), "needs a POSIX sh")
class Launcher(unittest.TestCase):
    def test_runs_this_checkout(self):
        env = {k: v for k, v in os.environ.items() if k != "BITABU_PLUGIN"}
        env["PATH"] = os.pathsep.join([str(Path(sys.executable).parent), env.get("PATH", "")])
        out = subprocess.run(["sh", str(ROOT / "bin" / "bitabu"), "hook", "--help"], capture_output=True,
                             text=True, env=env)
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertIn("session-start", out.stdout)

    def test_no_python_never_breaks_a_hook(self):
        with tempfile.TemporaryDirectory() as empty:                       # a PATH with no Python on it
            out = subprocess.run([shutil.which("sh"), str(ROOT / "bin" / "bitabu"), "hook", "session-start"],
                                 capture_output=True, text=True, env={"PATH": empty})
        self.assertEqual(out.returncode, 0)
        self.assertIn("needs Python 3.10", json.loads(out.stdout)["systemMessage"])


if __name__ == "__main__":
    unittest.main()
