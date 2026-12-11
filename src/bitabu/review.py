"""`bitabu pr`: what a branch means for the plan, as the Markdown comment a GitHub Action keeps on each pull request.

The graph is the one `bitabu build` made with the pull request in it; the usual questions are asked and kept to the
pull request's own commits and files. A warning, not a check: the person decides.
"""
from __future__ import annotations

from pathlib import Path

from . import brief, queries, rules, specs
from .relate_client import Relate

MARK = "<!-- bitabu -->"          # the workflow finds its own comment by this first line
SHOWN = 10                        # items per section before "… and N more"
CODE_FILES = 10                   # code files of the pull request asked for who knows them

TICKED = """
MATCH (t:Task)-[:COMPLETED_IN]->(c:Commit) WHERE c.sha IN $shas
RETURN DISTINCT t.key AS task, t.title AS title ORDER BY task
"""


def pr_commits(repo: Path, base: str, head: str) -> set[str]:
    return set(specs.git(repo, "rev-list", "--no-merges", f"{base}..{head}").split())


def pr_files(repo: Path, base: str, head: str) -> list[str]:
    """Files the branch changed since it left `base` (three dots: from where it forked)."""
    return [f for f in specs.git(repo, "diff", "--name-only", f"{base}...{head}").splitlines() if f]


def _code(path: str) -> bool:
    return not path.endswith((".md", ".mdx", ".txt"))


def _kept(rows: list[dict], shas: set[str]) -> list[dict]:
    """Rows of stale_tasks or stale_docs with only the files a commit of the pull request changed."""
    out = []
    for r in rows:
        files = [dict(f, changes=[c for c in f["changes"] if c["sha"] in shas]) for f in r["files"]]
        files = [f for f in files if f["changes"]]
        if files:
            out.append(dict(r, files=files))
    return out


def report(db: Relate, repo: Path, base: str, head: str) -> dict:
    shas = pr_commits(repo, base, head)
    files = pr_files(repo, base, head)
    stored = [queries.stored(repo.name, f) for f in files]
    author = specs.git(repo, "log", "-1", "--format=%aN", head).strip()
    people: dict[str, int] = {}
    sole: list[tuple[str, str]] = []
    since = queries.window_start(db)
    for f in [f for f in files if _code(f)][:CODE_FILES]:
        for p in db.read(queries.CONTEXT_PEOPLE, path=queries.stored(repo.name, f), limit=3):
            if p["name"] != author:
                people[p["name"]] = people.get(p["name"], 0) + p["commits"]
        one = queries.sole_knower(db, queries.stored(repo.name, f), since) if since else None
        if one and one["name"] != author:
            sole.append((f, one["name"]))
    return {
        "base": base, "head": head, "commits": len(shas), "files": files,
        "stale_tasks": _kept(queries.stale_tasks(db), shas),
        "stale_docs": _kept(queries.stale_docs(db), shas),
        "read_first": db.read(brief.ENTRIES, paths=stored) if stored else [],
        "coupled": [(queries.rel(r["file"]), r["times"]) for r in db.read(brief.COUPLED, paths=stored, limit=8)]
                   if stored else [],
        "people": sorted(people.items(), key=lambda p: (-p[1], p[0])),
        "sole": sole,
        "ticked": db.read(TICKED, shas=sorted(shas)) if shas else [],
        "rules": [{"rule": r.rule.name, "items": r.items, "error": r.error}
                  for r in rules.broken(rules.run(db, rules.load(repo)))],
    }


def _section(title: str, lines: list[str]) -> list[str]:
    if not lines:
        return []
    more = [f"- … and {len(lines) - SHOWN} more"] if len(lines) > SHOWN else []
    return ["", f"**{title}**", ""] + lines[:SHOWN] + more


def format_markdown(r: dict) -> str:
    out = [MARK, "### BitaBu: what this pull request means for the plan"]
    body: list[str] = []
    body += _section("Done tasks it leaves behind (re-read their wording)", [
        f"- `{t['task']}` {queries._short(t['title'], 80)}: "
        + ", ".join(f"`{queries.rel(f['file'])}`" for f in t["files"]) for t in r["stale_tasks"]])
    body += _section("Docs it leaves behind", [
        f"- `{queries.rel(d['doc'])}` mentions " + ", ".join(f"`{queries.rel(f['file'])}`" for f in d["files"])
        for d in r["stale_docs"]])
    body += _section("Pitfalls and decisions on its files", [
        f"- [{e['type']}] {queries._short(e['text'], 200)}" for e in r["read_first"]])
    body += _section("Files that usually change with these, not in this pull request", [
        f"- `{f}` ({n} commits together)" for f, n in r["coupled"]])
    body += _section("Who knows its code files (most commits on them)", [
        f"- {name}: {queries._n(n, 'commit')}" for name, n in r["people"]])
    body += _section(f"Known by one person (the last {queries.SOLE_DAYS} days of the history)", [
        f"- Only {name} changed `{f}`: a review from them is worth asking for." for f, name in r.get("sole", [])])
    body += _section("Tasks it ticks", [f"- `{t['task']}` {queries._short(t['title'], 80)}" for t in r["ticked"]])
    body += _section("The team's rules it breaks (.bitabu-rules/)", [
        f"- {b['rule']}: " + (f"could not run ({b['error'][:120]})" if b["error"]
                              else ", ".join(f"`{i}`" for i in b["items"][:5]))
        for b in r.get("rules", [])])
    if not body:
        body = ["", "Nothing in the plan or the log depends on what this pull request changes."]
    return "\n".join(out + body + ["", "_From the Relate graph of this pull request. A warning, not a check: the "
                                       "person decides._"]) + "\n"
