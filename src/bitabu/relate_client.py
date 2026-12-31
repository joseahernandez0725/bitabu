"""Talk to Relate through `relate serve --mcp stdio`.

The same channel every agent uses, the same on Linux and Windows, and no
language binding to install: only the `relate` binary on PATH.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
from pathlib import Path
from typing import Any, Iterable

PROTOCOL = "2025-06-18"
# Relate 1.7.0 cuts what its MCP tools answer at 100 rows or 64 KiB; BitaBu needs every row. Set as variables, not
# as `serve` flags: a Relate from before the limits ignores a variable it does not know.
NO_LIMITS = {"RELATE_MAX_ROWS": "0", "RELATE_MAX_OUTPUT_BYTES": "0"}


class RelateError(RuntimeError):
    pass


def find_relate() -> str:
    exe = shutil.which("relate")
    if exe:
        return exe
    # The Windows installer puts relate.exe here; a fresh shell may not have it on PATH yet.
    local = os.environ.get("LOCALAPPDATA")
    if local:
        candidate = Path(local) / "Programs" / "relate" / "relate.exe"
        if candidate.exists():
            return str(candidate)
    raise RelateError("relate is not on PATH. Install it from https://relatedb.ai/")


class Relate:
    """One MCP stdio session against one directory store."""

    def __init__(self, database: Path, read_only: bool = False):
        self.database = Path(database)
        args = [find_relate(), "serve", "--mcp", "stdio", "--database", str(self.database)]
        if read_only:
            args.append("--read-only")
        self._proc = subprocess.Popen(
            args,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            env={**os.environ, **NO_LIMITS},
        )
        self._next_id = 0
        self._request("initialize", {
            "protocolVersion": PROTOCOL,
            "capabilities": {},
            "clientInfo": {"name": "bitabu", "version": "0.1.0"},
        })
        self._send({"jsonrpc": "2.0", "method": "notifications/initialized"})

    # -- plumbing -----------------------------------------------------------
    def _send(self, msg: dict) -> None:
        assert self._proc.stdin is not None
        self._proc.stdin.write(json.dumps(msg) + "\n")
        self._proc.stdin.flush()

    def _request(self, method: str, params: dict) -> dict:
        self._next_id += 1
        mid = self._next_id
        self._send({"jsonrpc": "2.0", "id": mid, "method": method, "params": params})
        assert self._proc.stdout is not None
        while True:
            line = self._proc.stdout.readline()
            if not line:
                err = self._proc.stderr.read() if self._proc.stderr else ""
                raise RelateError(f"relate closed the session: {err.strip()[:500]}")
            msg = json.loads(line)
            if msg.get("id") != mid:
                continue  # a notification
            if "error" in msg:
                raise RelateError(str(msg["error"]))
            return msg["result"]

    def _tool(self, name: str, arguments: dict) -> dict:
        result = self._request("tools/call", {"name": name, "arguments": arguments})
        text = "".join(c.get("text", "") for c in result.get("content", []))
        if result.get("isError"):
            raise RelateError(f"{name}: {text[:500]}")
        try:
            payload = json.loads(text)
        except json.JSONDecodeError as exc:
            raise RelateError(f"{name}: unexpected answer {text[:200]}") from exc
        if payload.get("error"):
            raise RelateError(f"{name}: {payload['error']}")
        return payload

    # -- public -------------------------------------------------------------
    def read(self, statement: str, **params: Any) -> list[dict]:
        args: dict = {"statement": statement}
        if params:
            args["parameters"] = params
        payload = self._tool("read_cypher", args)
        rows = payload.get("rows", [])
        if payload.get("truncated"):                 # part of an answer read as the whole one is worse than an error
            raise RelateError(f"read_cypher: relate returned only the first {len(rows)} rows of the answer")
        return rows

    def write(self, statement: str, **params: Any) -> dict:
        args: dict = {"statement": statement}
        if params:
            args["parameters"] = params
        return self._tool("write_cypher", args).get("stats", {})

    def write_rows(self, statement: str, rows: Iterable[dict], batch: int = 500) -> int:
        """Run an `UNWIND $rows AS row ...` statement in batches."""
        chunk: list[dict] = []
        total = 0
        for row in rows:
            chunk.append(row)
            if len(chunk) >= batch:
                self.write(statement, rows=chunk)
                total += len(chunk)
                chunk = []
        if chunk:
            self.write(statement, rows=chunk)
            total += len(chunk)
        return total

    def close(self) -> None:
        if self._proc.poll() is None:
            try:
                assert self._proc.stdin is not None
                self._proc.stdin.close()
                self._proc.wait(timeout=10)
            except Exception:
                self._proc.kill()
                self._proc.wait()
        for stream in (self._proc.stdout, self._proc.stderr):
            if stream is not None:
                stream.close()

    def __enter__(self) -> "Relate":
        return self

    def __exit__(self, *exc) -> None:
        self.close()
