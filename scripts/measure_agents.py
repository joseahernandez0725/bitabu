"""Measure the same questions in fresh Claude Code chats, on two copies of a public repository: one with BitaBu (graph,
hooks and MCP tools) and one with nothing. Each question runs several times in each copy with `claude -p`; every run's
turns, tokens and tool calls are read from Claude Code's own JSON output, never asked to the agent, and its answer is
scored against a list made by hand.

    python scripts/measure_agents.py setup   --workdir D:/medicion/tomation
    python scripts/measure_agents.py run     --workdir D:/medicion/tomation --runs 5
    python scripts/measure_agents.py report  --workdir D:/medicion/tomation --out docs/measurements/<date>-tomation

The workdir must not be inside a folder with a `.mcp.json` or Claude Code settings: those reach every chat opened in
its subfolders (the lesson of the first, discarded round of 2026-12-01). Each run also loads only the MCP servers given
here (`--strict-mcp-config`) and only the copy's own settings (`--setting-sources project,local`), so the copy without
BitaBu never gets its tools, even when the BitaBu plugin is installed for the user; `report` checks it run by run.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import statistics
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
EXPECTED = HERE / "measure_agents_expected.json"
VARIANTS = ("bitabu", "control")
# Edits are refused in both copies; everything else an agent would normally use stays available to both.
ALLOWED = ["Read", "Grep", "Glob", "Bash", "PowerShell", "mcp__bitabu"]
DISALLOWED = ["Edit", "Write", "NotebookEdit", "MultiEdit"]


def load_expected() -> dict:
    return json.loads(EXPECTED.read_text(encoding="utf-8"))


def sh(*args: str, cwd: Path | None = None) -> str:
    return subprocess.run(list(args), cwd=cwd, capture_output=True, text=True, encoding="utf-8",
                          errors="replace", check=True).stdout


def copy_dir(workdir: Path, variant: str) -> Path:
    return workdir / variant / "repo"


def mcp_config(workdir: Path, variant: str) -> Path:
    return workdir / variant / "mcp.json"


def setup(args) -> None:
    exp = load_expected()
    bitabu = shutil.which("bitabu")
    if not bitabu:
        sys.exit("bitabu is not on the PATH: activate the environment where BitaBu is installed")
    for variant in VARIANTS:
        repo = copy_dir(args.workdir, variant)
        if not repo.exists():
            repo.parent.mkdir(parents=True, exist_ok=True)
            sh("git", "clone", "-q", exp["repository"], str(repo))
        sh("git", "-C", str(repo), "checkout", "-q", "--detach", exp["commit"])
        servers = {}
        if variant == "bitabu":
            sh(bitabu, "--repo", str(repo), "build")
            sh(bitabu, "--repo", str(repo), "hooks", "install")
            servers = {"bitabu": {"command": bitabu, "args": ["--repo", str(repo), "mcp"]}}
        mcp_config(args.workdir, variant).write_text(json.dumps({"mcpServers": servers}, indent=2), encoding="utf-8")
        print(f"{variant}: {repo} at {exp['commit']}")


def claude_command(args, variant: str, question: str) -> list[str]:
    return [args.claude, "-p", question, "--output-format", "stream-json", "--verbose",
            "--model", args.model, "--strict-mcp-config", "--mcp-config", str(mcp_config(args.workdir, variant)),
            "--setting-sources", "project,local", "--no-session-persistence",
            "--allowedTools", *ALLOWED, "--disallowedTools", *DISALLOWED]


def clean_env() -> dict:
    """The environment of a terminal: when this script runs inside a Claude Code session, the variables that session
    gives its children (its own login, proxy and settings) must not reach the chats being measured."""
    return {k: v for k, v in os.environ.items()
            if not (k.startswith(("CLAUDE", "ANTHROPIC_")) and k not in ("CLAUDE_BIN", "CLAUDE_CONFIG_DIR"))}


def run(args) -> None:
    exp = load_expected()
    raw = args.workdir / "raw"
    raw.mkdir(exist_ok=True)
    for n in range(1, args.runs + 1):
        for qid in args.questions or exp["questions"]:
            question = exp["questions"][qid]["text"]
            for variant in VARIANTS:            # alternate the copies so neither always runs first
                if n % 2 == 0:
                    variant = VARIANTS[1 - VARIANTS.index(variant)]
                out = raw / f"{qid}-{variant}-{n}.jsonl"
                if out.exists() and '"exit": 0' in out.read_text(encoding="utf-8").splitlines()[-1]:
                    continue                    # done; a failed run is tried again
                repo = copy_dir(args.workdir, variant)
                start = time.time()
                proc = subprocess.run(claude_command(args, variant, question), cwd=repo, capture_output=True,
                                      text=True, encoding="utf-8", errors="replace", timeout=args.timeout,
                                      env=clean_env())
                dirty = sh("git", "-C", str(repo), "status", "--porcelain", "--untracked-files=no")
                meta = {"type": "measure_meta", "question": qid, "variant": variant, "run": n,
                        "seconds": round(time.time() - start, 1), "exit": proc.returncode,
                        "tracked_files_changed": bool(dirty.strip()), "stderr": proc.stderr[-2000:]}
                out.write_text(proc.stdout + json.dumps(meta) + "\n", encoding="utf-8")
                print(f"{qid} {variant} run {n}: exit {proc.returncode}, {meta['seconds']} s")


def parse_run(path: Path, workdir: Path) -> dict:
    events = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.startswith("{")]
    meta = next(e for e in events if e.get("type") == "measure_meta")
    init = next((e for e in events if e.get("type") == "system" and e.get("subtype") == "init"), {})
    result = next((e for e in events if e.get("type") == "result"), {})
    seen, calls, contexts = set(), [], []
    for e in events:
        if e.get("type") != "assistant":
            continue
        msg = e["message"]
        for block in msg.get("content", []):
            if block.get("type") == "tool_use":
                calls.append(block["name"])
        if msg.get("id") in seen:                       # one API response can arrive as several events
            continue
        seen.add(msg.get("id"))
        u = msg.get("usage", {})
        contexts.append(u.get("input_tokens", 0) + u.get("cache_creation_input_tokens", 0)
                        + u.get("cache_read_input_tokens", 0))
    answer = result.get("result", "") or ""
    line = next((ln for ln in reversed(answer.splitlines()) if ln.strip().strip("*`").upper().startswith("TASKS:")), "")
    named = sorted({k.strip().strip("`*.") for k in line.split(":", 1)[1].split(",")} - {""}) if line else []
    u = result.get("usage", {})
    return {
        "question": meta["question"], "variant": meta["variant"], "run": meta["run"], "seconds": meta["seconds"],
        "exit": meta["exit"], "tracked_files_changed": meta["tracked_files_changed"],
        "turns": result.get("num_turns"), "api_calls": len(contexts),
        "final_context": contexts[-1] if contexts else None,
        "processed_input": sum(contexts),               # input tokens read across every API call of the chat
        "output_tokens": u.get("output_tokens"), "cost_usd": result.get("total_cost_usd"),
        "tool_calls": calls, "bitabu_tools_loaded": any(t.startswith("mcp__bitabu") for t in init.get("tools", [])),
        "named": named, "answer": answer.replace(str(workdir), "<workdir>").replace(str(workdir).replace("\\", "/"),
                                                                                    "<workdir>"),
    }


def score(row: dict, q: dict) -> dict:
    expected, optional = set(q["expected"]), set(q.get("optional", []))
    named = {k if "/" in k or "spec" not in q else f"{q['spec']}/{k}" for k in row["named"]}
    found = named & expected
    return {"recall": len(found) / len(expected),
            "precision": (len(named & (expected | optional)) / len(named)) if named else None,
            "missed": sorted(expected - named), "wrong": sorted(named - expected - optional)}


def med_range(values: list, percent: bool = False) -> str:
    values = [v for v in values if v is not None]
    if not values:
        return "–"
    fmt = (lambda v: f"{v:.0%}") if percent else (lambda v: f"{v:,.0f}" if v >= 100 else f"{v:.3g}")
    return f"{fmt(statistics.median(values))} ({fmt(min(values))}–{fmt(max(values))})"


def report(args) -> None:
    exp = load_expected()
    rows = []
    for path in sorted((args.workdir / "raw").glob("*.jsonl")):
        row = parse_run(path, args.workdir)
        row.update(score(row, exp["questions"][row["question"]]))
        rows.append(row)
    problems = [f"{r['question']} {r['variant']} {r['run']}" for r in rows
                if r["exit"] or r["tracked_files_changed"] or r["turns"] is None
                or r["bitabu_tools_loaded"] != (r["variant"] == "bitabu")
                or (r["variant"] == "control" and any(t.startswith("mcp__bitabu") for t in r["tool_calls"]))]
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "runs.json").write_text(json.dumps(rows, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    lines = []
    for qid, q in exp["questions"].items():
        lines += [f"### {qid}: {q['title']}", "", "| | Without BitaBu | With BitaBu |", "|---|---:|---:|"]
        for label, key in (("Runs", None), ("Turns", "turns"), ("Input tokens processed, whole chat", "processed_input"),
                           ("Final context", "final_context"), ("Output tokens", "output_tokens"),
                           ("Cost (USD, as Claude Code reports it)", "cost_usd"), ("Seconds", "seconds"),
                           ("Recall", "recall"), ("Precision", "precision")):
            cells = []
            for variant in ("control", "bitabu"):
                sel = [r for r in rows if r["question"] == qid and r["variant"] == variant]
                cells.append(str(len(sel)) if key is None
                             else med_range([r[key] for r in sel], percent=key in ("recall", "precision")))
            lines.append(f"| {label} | {cells[0]} | {cells[1]} |")
        lines.append("")
    lines.append("Median (lowest–highest) over the runs. Runs with a problem: " + (", ".join(problems) or "none") + ".")
    (args.out / "table.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    p.add_argument("command", choices=("setup", "run", "report"))
    p.add_argument("--workdir", type=Path, required=True)
    p.add_argument("--runs", type=int, default=5)
    p.add_argument("--questions", nargs="*", help="question ids from measure_agents_expected.json (default: all)")
    p.add_argument("--claude", default=os.environ.get("CLAUDE_BIN", "claude"))
    p.add_argument("--model", default="claude-opus-5-5")
    p.add_argument("--timeout", type=int, default=1800, help="seconds per run")
    p.add_argument("--out", type=Path, default=Path("measurement"))
    args = p.parse_args()
    args.workdir = args.workdir.resolve()
    {"setup": setup, "run": run, "report": report}[args.command](args)


if __name__ == "__main__":
    main()
