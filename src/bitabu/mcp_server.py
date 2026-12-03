"""`bitabu mcp`: the named tools over MCP stdio, for any agent (Claude Code, Codex, Gemini CLI, Cursor, Kiro).

Each call opens the graph read-only for that call only, so `bitabu build` can rebuild it
between calls and hooks can read it at the same time.
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

from . import __version__, coord, queries, spec_edit, sync, writer
from .relate_client import Relate, RelateError

PROTOCOL = "2025-06-18"

TOOLS = [
    {
        "name": "since_last_sync",
        "description": ("What changed since the last chat on this machine: commits, new decisions, pitfalls and "
                        "spec changes, what waits for the person's approval, the open stage, and whether the graph "
                        "is behind. Call it when you start, instead of re-reading long project files."),
        "inputSchema": {"type": "object", "properties": {}},
    },
    {
        "name": "context_for",
        "description": ("What to know before touching a file: the tasks that implement it and the requirements "
                        "they cover, the docs that mention it, whether any of them may be stale, its recent commits "
                        "and the files that usually change with it. Call it before editing a file."),
        "inputSchema": {"type": "object", "properties": {
            "path": {"type": "string", "description": "Repo-relative path, e.g. src/app/job.py"}},
            "required": ["path"]},
    },
    {
        "name": "stale_tasks",
        "description": ("Done tasks whose implementing code changed after the task was ticked, by a commit that did "
                        "not revisit the spec. Each one comes with the commit that caused it."),
        "inputSchema": {"type": "object", "properties": {
            "limit": {"type": "integer", "default": 20},
            "loose": {"type": "boolean", "default": False,
                      "description": "Also files only mentioned by the task, not in its completion commit."}}},
    },
    {
        "name": "stale_docs",
        "description": ("Docs (design, steering, ADRs, READMEs, guides) that mention code files changed after the "
                        "doc was last edited, ranked by how many later changes they missed."),
        "inputSchema": {"type": "object", "properties": {"limit": {"type": "integer", "default": 15}}},
    },
    {
        "name": "propose_decision",
        "description": ("Record a decision taken in this conversation, with its reason, in the project's log. "
                        "Call it when the person and you settle on something that a future chat should know "
                        "(an approach, a rule, a trade-off). It is written as 'proposed' and only counts once the "
                        "person confirms it with `bitabu log confirm`. To change an earlier decision, pass its id "
                        "in `supersedes`; never edit the old one."),
        "inputSchema": {"type": "object", "properties": {
            "text": {"type": "string", "description": "One or two lines: what was decided."},
            "why": {"type": "string", "description": "The reason."},
            "affects": {"type": "array", "items": {"type": "string"},
                        "description": "Repo-relative paths the decision is about."},
            "supersedes": {"type": "string", "description": "Id of the decision this one replaces, if any."}},
            "required": ["text", "why"]},
    },
    {
        "name": "claim",
        "description": ("Take a task and the files it will touch, so other chats working in this repository are "
                        "warned before editing them. A warning, not a lock. Use the session id that BitaBu gave "
                        "this chat when it started. Returns the chats that already hold any of those files."),
        "inputSchema": {"type": "object", "properties": {
            "session": {"type": "string", "description": "This chat's session id (given at session start)."},
            "task": {"type": "string", "description": "What this chat is doing, in a few words."},
            "files": {"type": "array", "items": {"type": "string"}, "description": "Repo-relative paths."}},
            "required": ["task", "files"]},
    },
    {
        "name": "release",
        "description": "Let go of files this chat claimed (all of them if none are given), e.g. when a task is done.",
        "inputSchema": {"type": "object", "properties": {
            "session": {"type": "string"},
            "files": {"type": "array", "items": {"type": "string"}}}},
    },
    {
        "name": "claims",
        "description": ("Which chats are working in this repository on this machine, since when, and which "
                        "files each holds and for what task. Call it to see what is free before starting."),
        "inputSchema": {"type": "object", "properties": {}},
    },
    {
        "name": "spec_item",
        "description": ("The exact current text of one requirement (acceptance criterion) or task in the specs, "
                        "with its file and lines. Read it before proposing a change to it."),
        "inputSchema": {"type": "object", "properties": {
            "kind": {"type": "string", "enum": ["requirement", "task"]},
            "key": {"type": "string", "description": "<spec>/<number>, e.g. reminders/1.2"}},
            "required": ["kind", "key"]},
    },
    {
        "name": "propose_spec_change",
        "description": ("Propose new wording for one requirement or task when the code no longer matches it "
                        "(for example after stale_tasks or context_for warned). The spec is NOT changed: the "
                        "proposal waits for the person, who applies it with `bitabu spec apply` or turns it down. "
                        "Give the reason and, if known, the commit that made the old text untrue."),
        "inputSchema": {"type": "object", "properties": {
            "kind": {"type": "string", "enum": ["requirement", "task"]},
            "key": {"type": "string", "description": "<spec>/<number>"},
            "new": {"type": "string", "description": "The new wording."},
            "why": {"type": "string", "description": "Why the old wording is no longer true."},
            "old": {"type": "string", "description": "Exact text to replace; default: the whole wording."},
            "evidence": {"type": "string", "description": "Commit sha that made the old text untrue."}},
            "required": ["kind", "key", "new", "why"]},
    },
    {
        "name": "propose_pitfall",
        "description": ("Record something non-obvious that whoever touches certain files must know (a trap, a "
                        "constraint, a thing that broke). It is shown first in context_for for those files once "
                        "confirmed. Written as 'proposed'; the person confirms it."),
        "inputSchema": {"type": "object", "properties": {
            "text": {"type": "string", "description": "The pitfall, and what to do about it."},
            "affects": {"type": "array", "items": {"type": "string"},
                        "description": "Repo-relative paths where it applies."}},
            "required": ["text", "affects"]},
    },
]


class Server:
    def __init__(self, repo: Path, graph: Path):
        self.repo = repo
        self.graph = graph
        self.session = os.environ.get("BITABU_SESSION") or f"mcp-{os.getpid()}"  # fallback only

    def call(self, name: str, args: dict) -> str:
        if name == "since_last_sync":
            text = sync.summary(self.repo, self.graph)
            sync.mark(self.repo)
            return text
        if name in ("claim", "release", "claims"):
            session = args.get("session") or self.session
            if name == "claims":
                return coord.format_board(coord.board(self.repo), me=session)
            if name == "release":
                n = coord.release(self.repo, session, list(args.get("files") or []) or None)
                return f"Released {n} claim{'' if n == 1 else 's'} of session {session}."
            files = list(args.get("files") or [])
            if not files:
                raise ValueError("claim needs the files the task will touch")
            conflicts = coord.claim(self.repo, session, args.get("task") or "unnamed task", files)
            note = "" if args.get("session") else (f" (no session id given; used {session}: pass the id from "
                                                  "session start so the edit hooks recognise this chat)")
            text = f"Session {session} holds {', '.join(files)} for: {args.get('task')}.{note}"
            for c in conflicts:
                text += "\nWARNING: " + coord.warning([c])
            return text
        if name == "spec_item":
            return spec_edit.item_text(self.repo, args.get("kind", ""), args.get("key", ""))
        if name == "propose_spec_change":
            w = spec_edit.propose_change(self.repo, args.get("kind", ""), args.get("key", ""),
                                         args.get("new", ""), args.get("why", ""), args.get("old", "") or "",
                                         args.get("evidence", "") or "")
            return (f"Proposed {w.id} in {w.stage}. The spec was not changed. "
                    f"Tell the person it is waiting for them: `bitabu spec apply {w.id}` to change the spec, "
                    f"or `bitabu spec reject {w.id}`.")
        if name in ("propose_decision", "propose_pitfall"):
            type_ = "decision" if name == "propose_decision" else "pitfall"
            w = writer.propose(self.repo, type_, args.get("text", ""), args.get("why", ""),
                               list(args.get("affects") or []), args.get("supersedes", "") or "")
            notes = "".join(f"\nnote: {n}" for n in w.notes)
            return (f"Proposed {type_} {w.id} in {w.stage} ({w.path}).{notes}\n"
                    f"It counts once the person confirms it: `bitabu log confirm {w.id}`. "
                    "Tell them it is waiting for their approval.")
        if not self.graph.exists():
            return f"No graph at {self.graph}. Run `bitabu build` in {self.repo}."
        with Relate(self.graph, read_only=True) as db:
            if name == "context_for":
                return queries.format_context(queries.context_for(db, self.repo.name, args["path"]))
            if name == "stale_tasks":
                rows = queries.stale_tasks(db, strict=not args.get("loose", False))
                return queries.format_stale_tasks(rows, int(args.get("limit", 20)))
            if name == "stale_docs":
                return queries.format_stale_docs(queries.stale_docs(db), int(args.get("limit", 15)))
        raise KeyError(name)

    def handle(self, msg: dict) -> dict | None:
        method, mid = msg.get("method"), msg.get("id")
        if mid is None:
            return None  # notification
        if method == "initialize":
            result = {"protocolVersion": msg.get("params", {}).get("protocolVersion", PROTOCOL),
                      "capabilities": {"tools": {}},
                      "serverInfo": {"name": "bitabu", "version": __version__}}
        elif method == "ping":
            result = {}
        elif method == "tools/list":
            result = {"tools": TOOLS}
        elif method == "tools/call":
            params = msg.get("params", {})
            try:
                text = self.call(params.get("name", ""), params.get("arguments") or {})
                result = {"content": [{"type": "text", "text": text}], "isError": False}
            except KeyError:
                return {"jsonrpc": "2.0", "id": mid,
                        "error": {"code": -32602, "message": f"unknown tool {params.get('name')}"}}
            except (RelateError, ValueError) as exc:  # writer.LogError is a ValueError
                result = {"content": [{"type": "text", "text": f"error: {exc}"}], "isError": True}
        else:
            return {"jsonrpc": "2.0", "id": mid, "error": {"code": -32601, "message": f"no method {method}"}}
        return {"jsonrpc": "2.0", "id": mid, "result": result}


def serve(repo: Path, graph: Path) -> None:
    server = Server(repo, graph)
    stdin = open(sys.stdin.fileno(), encoding="utf-8", closefd=False)
    stdout = open(sys.stdout.fileno(), "w", encoding="utf-8", newline="\n", closefd=False)
    for line in stdin:
        if not line.strip():
            continue
        try:
            msg = json.loads(line)
        except json.JSONDecodeError:
            continue
        reply = server.handle(msg)
        if reply is not None:
            stdout.write(json.dumps(reply, ensure_ascii=False) + "\n")
            stdout.flush()
