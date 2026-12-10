"""`bitabu build`: derive the whole graph from the repo.

Everything here can be rebuilt from the checkout, so the graph is never
committed or synced: each machine (Linux or Windows) rebuilds its own.
"""
from __future__ import annotations

import shutil
import subprocess
import sys
import time
from pathlib import Path

from . import gitimport, ownlines, specs, stagegraph, worklog
from .relate_client import Relate, find_relate


def default_graph(repo: Path) -> Path:
    return repo / ".bitabu" / "graph"


def official_available() -> bool:
    if sys.platform.startswith("win"):
        return False  # Relate's extension channel serves macOS and Linux only
    out = subprocess.run([find_relate(), "extension", "list"], capture_output=True, text=True)
    return "git-to-graph" in out.stdout


def run_official(repo: Path, graph: Path) -> dict:
    """Relate's own git-to-graph, run from the folder above the checkout."""
    run = subprocess.run([find_relate(), "run", "git-to-graph", repo.name, "-d", str(graph)],
                         cwd=repo.parent, capture_output=True, text=True, encoding="utf-8", errors="replace")
    # its report goes to stderr, so `bitabu build` prints only JSON on stdout (found in the first CI run)
    sys.stderr.write(run.stdout + run.stderr)
    if run.returncode != 0:
        raise RuntimeError(f"relate run git-to-graph failed ({run.returncode}): {run.stderr.strip()[:300]}")
    summary = next((line.strip() for line in run.stdout.splitlines() if line.strip()), "")
    return {"importer": "official git-to-graph", "official_report": summary.split(" — ")[0]}


def build(repo: Path, graph: Path | None = None, importer: str = "auto") -> dict:
    repo = repo.resolve()
    graph = (graph or default_graph(repo)).resolve()
    if graph.exists():
        shutil.rmtree(graph)
    graph.parent.mkdir(parents=True, exist_ok=True)
    t0 = time.perf_counter()
    result: dict = {"repo": str(repo), "graph": str(graph)}

    use_official = importer == "official" or (importer == "auto" and official_available())
    history = gitimport.read_history(repo)
    if use_official:
        try:
            result |= run_official(repo, graph)
        except RuntimeError as exc:
            if importer == "official":
                raise
            # installed but unable to run here, e.g. git-to-graph 0.14 needs glibc 2.39 and Debian 12 has 2.36 (found
            # in a Codespace): BitaBu's importer writes the same schema, so the build goes on and says why
            sys.stderr.write(f"bitabu: the official git-to-graph failed, so BitaBu's importer built the graph "
                             f"(same schema): {exc}\n")
            result["official_failed"] = str(exc)
            use_official = False
            if graph.exists():
                shutil.rmtree(graph)
    with Relate(graph) as db:
        if not use_official:
            result["importer"] = "built-in (git-to-graph schema)"
            result["git"] = gitimport.import_history(db, repo)
        t1 = time.perf_counter()
        idx = specs.index_repo(db, repo, history)
        result["index"] = vars(idx)
        wl = worklog.load(repo)
        result["worklog"] = {"entries": worklog.index_worklog(db, repo, wl),
                             "errors": len(wl.errors),
                             "renames": worklog.index_renames(db, repo)}
        result["stages"] = stagegraph.index_stages(db, repo, wl)
        result["own_lines"] = ownlines.index_own_lines(db, repo)
        result["seconds"] = {"git": round(t1 - t0, 2), "index": round(time.perf_counter() - t1, 2)}
    return result
