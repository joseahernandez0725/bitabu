"""`bitabu hook <event>`: what the agent's environment runs at fixed moments.

Hooks do not depend on the agent remembering anything, so the critical parts live
here. Implemented for the hook protocols of Claude Code, Gemini CLI and Codex: JSON on stdin,
JSON on stdout. The three send the same fields (session_id, cwd, tool_input); they differ in
the edit tools, in where Codex names the file (inside the apply_patch text) and in how Gemini
stops a tool (decision/reason instead of permissionDecision). A hook never breaks the chat:
any failure ends quietly with exit code 0.

- session-start: register the chat; tell the agent its session id, who else is working, and
                 what changed since the last chat on this machine (since_last_sync).
- pre-edit:      if another live chat holds the file, or the file is outside the task this chat took, stop
                 that edit once and tell the agent why (it asks the person); the same edit made again within
                 10 minutes goes through.
                 It is also stopped once when another chat changed the file after this one last read it.
- post-edit:     the chat now holds the file it edited ("editing").
- post-read:     the chat knows the file as it is now (Codex has no read tool: there, only its own edits count).
- pre-shell:     the same stops for the files a shell command is about to write, read from its text (Claude Code).
- post-shell:    the chat now holds the files the command changed, as git sees them; if another chat held one, it is told.
- session-end:   release the chat's claims.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

from . import coord, mail, shell, sync, worklog, writer

AGENTS = ("claude-code", "gemini", "codex")
SHELL_SHOWN = 5                   # files named in one message about a command
EDIT_TOOLS = "Edit|Write|MultiEdit|NotebookEdit"
GEMINI_EDIT_TOOLS = "write_file|replace"
SHELL_TOOL = "Bash"              # Claude Code only: the other agents' shell tools were not tried
READ_TOOLS = {"claude-code": "Read", "gemini": "read_file"}
CODEX_EDIT_TOOLS = "apply_patch|Edit|Write"     # Codex reports every one of them as apply_patch
PATCH_FILE = re.compile(r"^\*\*\* (?:Add File|Update File|Delete File|Move to): (.+?)\s*$", re.M)


def repo_root(cwd: str) -> Path | None:
    out = subprocess.run(["git", "-C", cwd or ".", "rev-parse", "--show-toplevel"],
                         capture_output=True, text=True, encoding="utf-8")
    return Path(out.stdout.strip()) if out.returncode == 0 and out.stdout.strip() else None


def from_plugin() -> bool:
    """Run by the Claude Code plugin, whose hooks fire in every project of the machine (not one repository's
    settings, as `bitabu hooks install` writes)."""
    return os.environ.get("BITABU_PLUGIN") == "1"


def uses_bitabu(root: Path) -> bool:
    """A repository uses BitaBu when it has a log (committed, so every clone has it) or a graph (built here)."""
    return (root / ".worklog").is_dir() or (root / ".bitabu").is_dir()


def own_hooks_installed(root: Path) -> bool:
    """The repository's Claude Code settings already run BitaBu's hooks (`bitabu hooks install`): the plugin then
    stays quiet, or every hook would run twice."""
    for name in ("settings.local.json", "settings.json"):
        try:
            hooks = json.loads((root / ".claude" / name).read_text(encoding="utf-8")).get("hooks") or {}
        except (OSError, ValueError):
            continue
        for entries in hooks.values():
            for e in entries if isinstance(entries, list) else []:
                if any(OWN_COMMAND.search(str(h.get("command", "")).rstrip()) for h in e.get("hooks", [])):
                    return True
    return False


def relate_missing() -> str:
    try:
        from .relate_client import find_relate
        find_relate()
        return ""
    except Exception:
        return ("BitaBu needs the relate CLI for its graph and did not find it. Install it from https://relatedb.ai/ "
                "(on Linux and macOS: curl -sSfL https://relatedb.ai/install.sh | bash, then relate extension "
                "install git-to-graph); the board of chats works without it.")


def rel_path(root: Path, file_path: str) -> str | None:
    if not file_path:
        return None
    p = Path(file_path)
    if not p.is_absolute():
        p = root / p
    try:
        return Path(os.path.relpath(p.resolve(), root.resolve())).as_posix()
    except ValueError:      # another drive on Windows
        return None


def target_files(payload: dict) -> list[str]:
    """The files an edit tool is about to write. Claude Code and Gemini CLI name one in tool_input.file_path; Codex's
    apply_patch names them inside the patch text, one patch possibly touching several files."""
    tool_input = payload.get("tool_input") or {}
    if not isinstance(tool_input, dict):
        return []
    one = tool_input.get("file_path") or tool_input.get("notebook_path") or tool_input.get("absolute_path") \
        or tool_input.get("path")
    if one:
        return [one]
    patch = tool_input.get("command") or tool_input.get("patch") or tool_input.get("input") or ""
    if isinstance(patch, list):
        patch = "\n".join(str(p) for p in patch)
    return list(dict.fromkeys(PATCH_FILE.findall(patch))) if isinstance(patch, str) else []


def handle(event: str, payload: dict) -> dict | None:
    session = payload.get("session_id") or ""
    root = repo_root(payload.get("cwd") or os.getcwd())
    if not session or root is None:
        return None
    if from_plugin() and (not uses_bitabu(root) or own_hooks_installed(root)):
        return None                 # the plugin stays out of repositories that do not use BitaBu

    if event == "session-start":
        coord.start(root, session, payload.get("cwd", ""))
        others = [s for s in coord.board(root).sessions if s["session"] != session]
        lines = [f"BitaBu: this chat is session {session}. Before editing a file, call the MCP tool "
                 "context_for on it. To take a task, call claim with this session id and the spec task key "
                 "(e.g. checkout/2) to get its brief; call claims to see who holds what, and verify before "
                 "saying the task is done."]
        if from_plugin():
            lines.append("Without the MCP tools, the `bitabu` command does the same in the shell: bitabu claim "
                         f"<task> --session {session}, bitabu claims, bitabu verify --session {session}, "
                         f"bitabu context <file>, bitabu sync --peek --session {session}.")
        if others:
            lines.append(coord.format_board(coord.board(root), me=session))
        try:
            from .build import default_graph
            lines.append(f"The summary below is since_last_sync; call it with session {session} to refresh it.")
            lines.append(sync.summary(root, default_graph(root)))
            sync.mark(root, session)
        except Exception as exc:  # the summary is a help, never a blocker
            lines.append(f"(BitaBu could not summarise recent changes: {exc})")
        reply = {"hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": "\n".join(lines)}}
        try:
            if mail.used(root):
                mail.fetch(root, timeout=4)        # an answer that does not come is not waited for
                found = mail.untold(root, session)
                if found:
                    reply["hookSpecificOutput"]["additionalContext"] += (
                        "\nUnread messages from other machines. " + mail.format_messages(found, short=True))
                    reply["systemMessage"] = f"BitaBu: {mail_note(found)}"
        except Exception as exc:
            reply["hookSpecificOutput"]["additionalContext"] += f"\n(BitaBu could not read the messages: {exc})"
        missing = relate_missing()
        if missing:
            reply["hookSpecificOutput"]["additionalContext"] += "\n" + missing
            reply["systemMessage"] = " ".join(filter(None, (reply.get("systemMessage"), missing)))
        return reply

    rels = [r for r in (rel_path(root, f) for f in target_files(payload)) if r and not r.startswith("..")]

    if event == "pre-edit":
        coord.seen(root, session)
        replies = [r for r in (pre_edit(root, session, rel) for rel in rels) if r]
        # a patch over several files is stopped by the first file that stops it
        reply = next((r for r in replies if "hookSpecificOutput" in r), replies[0] if replies else None)
        return with_mail(root, session, reply)

    if event == "post-edit":
        if rels:
            coord.claim(root, session, coord.EDIT_LEASE, rels)
            coord.wrote(root, session, rels)
        return None

    if event == "post-read":
        if rels:
            coord.saw(root, session, rels)
        return None

    if event == "pre-shell":
        coord.seen(root, session)
        reply = pre_shell(root, session, payload)
        if not (reply and "hookSpecificOutput" in reply):       # a stopped command does not run
            shell.remember(root, session, str(payload.get("tool_use_id") or ""))
        return with_mail(root, session, reply)

    if event == "post-shell":
        return post_shell(root, session, payload)

    if event == "session-end":
        shell.forget(root, session)
        coord.end(root, session)
        return None
    return None


def mail_note(found: list[mail.Message]) -> str:
    senders = ", ".join(dict.fromkeys(m.sender for m in found))
    return f"{len(found)} unread message{'' if len(found) == 1 else 's'} from {senders} (bitabu inbox)."


def with_mail(root: Path, session: str, reply: dict | None) -> dict | None:
    """Tell this chat, once each, of messages that arrived since: with the reason when the edit is stopped anyway, else
    as context. A message stops no edit, and no edit waits for the network."""
    try:
        if not mail.used(root):
            return reply
        mail.fetch_later(root)
        found = mail.untold(root, session)
    except Exception:                               # mail never keeps the other warnings from being given
        return reply
    if not found:
        return reply
    text = "Unread messages from other machines. " + mail.format_messages(found, short=True)
    reply = dict(reply or {})
    reply["systemMessage"] = " ".join(filter(None, (reply.get("systemMessage") or "BitaBu:", mail_note(found))))
    spec = dict(reply.get("hookSpecificOutput") or {"hookEventName": "PreToolUse"})
    if "permissionDecisionReason" in spec:
        spec["permissionDecisionReason"] += "\n\n" + text
    else:
        spec["additionalContext"] = text
    reply["hookSpecificOutput"] = spec
    return reply


def pre_edit(root: Path, session: str, rel: str) -> dict | None:
    """Stop an edit once, with every reason at once: another chat holds the file, it is outside the task this chat
    took, or pitfalls and decisions are in force on it that this chat was not shown yet."""
    reasons, notes = [], []
    held = coord.holders(root, rel, session)
    tasks = [] if held else coord.outside_routes(root, session, rel)
    if tasks and any(coord.covers(r, rel) for r in worklog.stage_routes(worklog.load(root), writer.machine_name())):
        tasks = []                                 # the open stage said it would touch it
    if held or tasks:
        if coord.first_warning(root, session, rel):
            # Stop once and tell the agent why. "ask" is not enough: in auto or bypass permission
            # modes it is resolved without anyone seeing it (found in a real two-chat test).
            if held:
                reasons.append(coord.stop_message(held))
                notes.append(coord.warning(held))
            else:
                reasons.append(coord.outside_message(rel, tasks))
                notes.append(f"{rel} is outside the task this chat took ({', '.join(tasks)}).")
        elif held:
            notes.append(f"{rel} is also held by another chat; edited after the warning.")
        else:
            notes.append(f"{rel} is outside the task this chat took; edited after the warning.")
    change = coord.changed_since_read(root, session, rel)
    if change:
        coord.saw(root, session, [rel])            # told: the same edit made again goes through
        reasons.append(coord.lost_work_message(rel, change))
        notes.append(f"{change['who']} changed {rel} after this chat last read it.")
    if not coord.shown(root, session, rel):
        entries = worklog.in_force(root, rel)      # from the log: a hook never opens the graph
        if entries:
            coord.mark_shown(root, session, rel)
            reasons.append(coord.in_force_message(rel, entries))
            kinds = sorted({e.type for e in entries})
            notes.append(f"{rel} has {len(entries)} {' and '.join(kinds)} "
                         f"{'entry' if len(entries) == 1 else 'entries'} in force; the agent was shown them.")
    if not reasons:
        return {"systemMessage": "BitaBu: " + " ".join(notes)} if notes else None
    return {"systemMessage": "BitaBu: " + " ".join(notes),
            "hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                   "permissionDecisionReason": "BitaBu: " + "\n\n".join(reasons)}}


def shell_command(payload: dict) -> str:
    tool_input = payload.get("tool_input")
    command = tool_input.get("command") if isinstance(tool_input, dict) else ""
    return command if isinstance(command, str) else ""


def pre_shell(root: Path, session: str, payload: dict) -> dict | None:
    """Stop a command once when a file it is about to write would have stopped an edit, with the reasons of every
    file together: the command runs whole or not at all."""
    files, whole = shell.targets(root, Path(payload.get("cwd") or root), shell_command(payload))
    others = [c["file"] for c in coord.live_claims(root, exclude=session)]
    rels = []
    for f in files:                                 # a folder: the files other chats hold in it
        rels += [o for o in others if coord.covers(f, o)] if (root / f).is_dir() else [f]
    if whole:                                       # it throws away uncommitted work, also the other chats'
        modified = shell.dirty(root) or []
        rels += [m for m in modified if any(coord.covers(o, m) for o in others)]
    replies = [r for r in (pre_edit(root, session, rel) for rel in dict.fromkeys(rels)) if r]
    stops = [r["hookSpecificOutput"]["permissionDecisionReason"] for r in replies if "hookSpecificOutput" in r]
    if not replies:
        return None
    notes = " ".join(r["systemMessage"].removeprefix("BitaBu: ") for r in replies[:SHELL_SHOWN])
    if not stops:
        return {"systemMessage": f"BitaBu: {notes}"}
    more = len(stops) - SHELL_SHOWN
    text = "\n\n".join(s.removeprefix("BitaBu: ") for s in stops[:SHELL_SHOWN])
    return {"systemMessage": f"BitaBu: {notes}",
            "hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                   "permissionDecisionReason": "BitaBu: this command writes files; nothing was run. " + text
                                   + (f"\n\n… and {more} more files." if more > 0 else "")}}


def post_shell(root: Path, session: str, payload: dict) -> dict | None:
    files = shell.changed(root, session, str(payload.get("tool_use_id") or ""), shell_command(payload))
    if not files:
        return None
    # before taking them: who held them, unless this chat was already told and went ahead
    held = [(f, coord.holders(root, f, session)) for f in files]
    clashes = [dict(h[0], file=f) for f, h in held if h and coord.first_warning(root, session, f)]
    coord.claim(root, session, coord.EDIT_LEASE, files)
    coord.wrote(root, session, files)
    if not clashes:
        return None
    named = "; ".join(f"{c['file']} (held by {c['who']})" for c in clashes[:SHELL_SHOWN])
    if len(clashes) > SHELL_SHOWN:
        named += f"; and {len(clashes) - SHELL_SHOWN} more"
    return {"systemMessage": f"BitaBu: that command changed files another chat holds: {named}.",
            "hookSpecificOutput": {"hookEventName": payload.get("hook_event_name") or "PostToolUse", "additionalContext":
                                   f"BitaBu: that command changed files another chat holds: {named}. Tell the person now, "
                                   "and check with git diff that the other chat's work is still there."}}


def for_agent(reply: dict | None, agent: str) -> dict | None:
    """Claude Code's reply in the agent's own words. Codex reads Claude Code's shape; Gemini CLI stops a tool with
    decision/reason (the reason goes to the agent) and names its own events."""
    spec = (reply or {}).get("hookSpecificOutput") or {}
    if agent != "claude-code" and "additionalContext" in spec and spec.get("hookEventName") == "PreToolUse":
        reply = {k: v for k, v in reply.items() if k != "hookSpecificOutput"}   # before an edit only Claude Code reads it
    if not reply or agent != "gemini":
        return reply
    out = {k: v for k, v in reply.items() if k != "hookSpecificOutput"}
    spec = reply.get("hookSpecificOutput") or {}
    if spec.get("permissionDecision") == "deny":
        out.update(decision="deny", reason=spec.get("permissionDecisionReason", ""))
    elif "additionalContext" in spec:
        out["hookSpecificOutput"] = {"hookEventName": spec.get("hookEventName", ""),
                                     "additionalContext": spec["additionalContext"]}
    return out


def main(event: str, agent: str = "claude-code") -> int:
    try:
        # the agent sends UTF-8; on Windows sys.stdin would decode a pipe in the ANSI code page, and a path with
        # "é" would then name no repository, so the hook did nothing (found with a fresh install under C:\Users\José …)
        payload = json.loads(sys.stdin.buffer.read().decode("utf-8-sig", errors="replace") or "{}")
        reply = for_agent(handle(event, payload), agent)
        if reply:
            sys.stdout.write(json.dumps(reply))
    except Exception as exc:  # never break the chat
        sys.stderr.write(f"bitabu hook {event}: {exc}\n")
    return 0


# --------------------------------------------------------------------------- install
HOOK_EVENTS = ("session-start", "pre-edit", "post-edit", "post-read", "pre-shell", "post-shell", "session-end")


def self_command() -> str:
    """How the agent should call this BitaBu: its bare name when that name finds this same program on PATH, else the
    program's full path. Installed in a virtual environment that is not active when the agent starts, a bare `bitabu`
    names nothing, and hooks fail quietly by design. An active virtual environment does not count: the bare name finds
    it only because the person activated it in this shell, and a chat started later does not have it (found in a real
    two-chat test on Linux)."""
    me = Path(sys.argv[0])
    me = next((c for c in (me, me.with_suffix(".exe")) if c.is_file()), None)
    if me is None or me.stem not in ("bitabu", "bi"):
        return "bitabu"
    found = shutil.which(me.stem)
    if found and Path(found).resolve() == me.resolve() and not in_active_venv(Path(found)):
        return me.stem
    return '"' + me.resolve().as_posix() + '"'


def in_active_venv(program: Path) -> bool:
    """True when `program` sits in the scripts folder of the virtual environment this Python runs in."""
    if sys.prefix == sys.base_prefix:
        return False
    scripts = Path(sys.prefix) / ("Scripts" if os.name == "nt" else "bin")
    return program.parent.resolve() == scripts.resolve()


# The Claude Code plugin runs this checkout through bin/bitabu (hooks/hooks.json is this, written out)
PLUGIN_COMMAND = 'sh "${CLAUDE_PLUGIN_ROOT}/bin/bitabu"'

OWN_COMMAND = re.compile(r" hook (?:%s)(?: --agent [\w-]+)?$" % "|".join(HOOK_EVENTS))


def agent_hooks(command: str, agent: str = "claude-code") -> dict:
    """BitaBu's hooks in the agent's settings shape. Event names, edit tools and timeout units differ: Claude
    Code and Codex count seconds, Gemini CLI milliseconds. Codex gives a SessionEnd hook 1 s unless told otherwise
    and clamps it to 3 s (BitaBu's takes well under a tenth of a second)."""
    names = {"claude-code": ("SessionStart", "PreToolUse", "PostToolUse", "SessionEnd", EDIT_TOOLS, 10),
             "gemini": ("SessionStart", "BeforeTool", "AfterTool", "SessionEnd", GEMINI_EDIT_TOOLS, 10000),
             "codex": ("SessionStart", "PreToolUse", "PostToolUse", "SessionEnd", CODEX_EDIT_TOOLS, 10)}
    start, pre, post, end, tools, timeout = names[agent]
    suffix = "" if agent == "claude-code" else f" --agent {agent}"

    def entry(event: str, matcher: str | None = None) -> dict:
        limit = 3 if agent == "codex" and event == "session-end" else timeout
        h = {"type": "command", "command": f"{command} hook {event}{suffix}", "timeout": limit}
        if agent == "gemini":
            h = {"name": f"bitabu-{event}", **h}
        e = {"hooks": [h]}
        if matcher:
            e["matcher"] = matcher
        return e
    after = [entry("post-edit", tools)] + ([entry("post-read", READ_TOOLS[agent])] if agent in READ_TOOLS else [])
    out = {start: [entry("session-start")], pre: [entry("pre-edit", tools)], post: after, end: [entry("session-end")]}
    if agent == "claude-code":
        out[pre].append(entry("pre-shell", SHELL_TOOL))
        out[post].append(entry("post-shell", SHELL_TOOL))
        out["PostToolUseFailure"] = [entry("post-shell", SHELL_TOOL)]     # a command that failed may have written first
    return out


def claude_code_hooks(command: str) -> dict:
    return agent_hooks(command, "claude-code")


def settings_path(repo: Path, agent: str, local: bool = True) -> Path:
    if agent == "gemini":
        return repo / ".gemini" / "settings.json"
    if agent == "codex":
        return repo / ".codex" / "hooks.json"
    return repo / ".claude" / ("settings.local.json" if local else "settings.json")


def install(repo: Path, command: str = "bitabu", agent: str = "claude-code", local: bool = True) -> Path:
    """Merge BitaBu's hooks into the agent's project settings, keeping everything else."""
    path = settings_path(repo, agent, local)
    settings = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    hooks = settings.setdefault("hooks", {})
    for event, entries in agent_hooks(command, agent).items():
        kept = [e for e in hooks.get(event, [])     # BitaBu's own entries are replaced, whatever path they used
                if not any(OWN_COMMAND.search(h.get("command", "").rstrip()) for h in e.get("hooks", []))]
        hooks[event] = kept + entries
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(settings, indent=2) + "\n", encoding="utf-8")
    return path


def install_claude_code(repo: Path, command: str = "bitabu", local: bool = True) -> Path:
    return install(repo, command, "claude-code", local)


def mcp_line(command: str, agent: str = "claude-code") -> str:
    """How to give this agent BitaBu's MCP tools, once per repository (Codex: once per machine)."""
    if agent == "gemini":
        return f"gemini mcp add bitabu {command} mcp"
    if agent == "codex":
        return f"codex mcp add bitabu -- {command} mcp"
    return f"claude mcp add bitabu -- {command} mcp"


def trust_note(agent: str) -> str:
    if agent == "gemini":
        return "Gemini CLI runs project hooks in a trusted folder, and asks you before a new or changed hook runs"
    if agent == "codex":
        return "Codex runs project hooks only in a trusted project, after you review them with /hooks"
    return ""
