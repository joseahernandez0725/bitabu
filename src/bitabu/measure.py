"""`bitabu measure`: a dated, reproducible comparison of what an agent reads.

Per file, the fair comparison is: to know what applies to a file today, an agent reads
the instruction files (steering, CLAUDE.md, AGENTS.md…) plus every doc that mentions the
file; with BitaBu it reads the `context_for` answer. Measured on the files most often
changed, at one commit, on one date.

Tokens are estimated as characters / 4 unless an exact count is plugged in later; the
method is printed with the numbers.
"""
from __future__ import annotations

import datetime as _dt
import subprocess
from pathlib import Path

from . import queries
from .relate_client import Relate

INSTRUCTION_NAMES = ("claude.md", "agents.md", "gemini.md", ".cursorrules", "copilot-instructions.md")

TOP_FILES = """
MATCH (c:Commit)-[:TOUCHED]->(f:File)
WHERE NOT (f.path ENDS WITH '.md' OR f.path ENDS WITH '.json' OR f.path ENDS WITH '.lock'
           OR f.path ENDS WITH '.txt' OR f.path ENDS WITH '.yaml' OR f.path ENDS WITH '.yml')
WITH f, count(c) AS n WHERE n >= 2
RETURN f.path AS path, n ORDER BY n DESC, path LIMIT $limit
"""

MENTIONING_DOCS = """
MATCH (d:Doc)-[:MENTIONS]->(:File {path: $path})
WHERE NOT d.kind IN ['worklog', 'stage']
RETURN d.path AS doc
"""


def tokens(chars: int) -> int:
    return round(chars / 4)


def _git(repo: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True,
                          encoding="utf-8", errors="replace").stdout


def instruction_files(repo: Path) -> list[str]:
    tracked = _git(repo, "ls-files").splitlines()
    return sorted(p for p in tracked
                  if p.rsplit("/", 1)[-1].lower() in INSTRUCTION_NAMES
                  or ("/steering/" in "/" + p.lower() and p.lower().endswith(".md")))


def size(repo: Path, rel: str) -> int:
    try:
        return len((repo / rel).read_text(encoding="utf-8", errors="replace"))
    except OSError:
        return 0


def measure(repo: Path, graph: Path, files: list[str] | None = None, limit: int = 5) -> dict:
    repo = repo.resolve()
    prefix = repo.name
    rel = lambda p: p.split("/", 1)[1] if p.startswith(prefix + "/") else p  # noqa: E731
    instr = instruction_files(repo)
    instr_chars = sum(size(repo, p) for p in instr)
    rows = []
    with Relate(graph, read_only=True) as db:
        if files:
            targets = [f"{prefix}/{f}" for f in files]
        else:  # the most changed files that still exist today
            tracked = set(_git(repo, "ls-files").splitlines())
            targets = [r["path"] for r in db.read(TOP_FILES, limit=limit * 10)
                       if rel(r["path"]) in tracked][:limit]
        for path in targets:
            docs = sorted({rel(r["doc"]) for r in db.read(MENTIONING_DOCS, path=path)})
            docs_chars = sum(size(repo, d) for d in docs)
            answer = queries.format_context(queries.context_for(db, prefix, rel(path)))
            rows.append({"file": rel(path), "docs": len(docs), "today_chars": instr_chars + docs_chars,
                         "bitabu_chars": len(answer)})
    return {"date": _dt.date.today().isoformat(), "repo": prefix,
            "commit": _git(repo, "rev-parse", "--short", "HEAD").strip(),
            "instruction_files": instr, "instruction_chars": instr_chars, "rows": rows}


def format_measure(m: dict) -> str:
    out = [f"Token measurement — {m['repo']} at `{m['commit']}`, {m['date']}", "",
           "Per file: what an agent reads today to know what applies to it (the instruction files plus every doc "
           "that mentions the file) against BitaBu's `context_for` answer. Tokens estimated as characters / 4.", "",
           f"Instruction files ({len(m['instruction_files'])}, ~{tokens(m['instruction_chars']):,} tokens): "
           + (", ".join(f"`{p}`" for p in m["instruction_files"][:6]) or "none")
           + (" …" if len(m["instruction_files"]) > 6 else ""), "",
           "| File | Docs that mention it | Today (tokens) | BitaBu (tokens) | Ratio |",
           "|---|---:|---:|---:|---:|"]
    total_today = total_bitabu = 0
    for r in m["rows"]:
        t, b = tokens(r["today_chars"]), tokens(r["bitabu_chars"])
        total_today += t
        total_bitabu += b
        out.append(f"| `{r['file']}` | {r['docs']} | {t:,} | {b:,} | {t / max(b, 1):.0f}× |")
    if m["rows"]:
        n = len(m["rows"])
        out.append(f"| **average** | | **{total_today // n:,}** | **{total_bitabu // n:,}** | "
                   f"**{total_today / max(total_bitabu, 1):.0f}×** |")
    return "\n".join(out)
