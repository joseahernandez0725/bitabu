"""The team's own rules: each file in `.bitabu-rules/` holds a Cypher query that should return nothing.

    // rule: every acceptance criterion has a task
    // why: a criterion no task covers is never checked by verify or stale
    MATCH (r:Requirement {level: 2}) WHERE NOT EXISTS { MATCH (:Task)-[:COVERS]->(r) }
    RETURN r.key AS item

Each row is something that breaks the rule; its first column is what is shown. The rules run on a graph opened
read-only, so one that tries to write fails and writes nothing. They warn (in `bitabu rules` and in `verify`), never
fail a check, unless `bitabu rules --strict` is asked for.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from .relate_client import Relate, RelateError

RULES_DIR = ".bitabu-rules"


@dataclass
class Rule:
    name: str
    why: str
    query: str
    file: str


@dataclass
class Result:
    rule: Rule
    items: list[str] = field(default_factory=list)
    error: str = ""


def load(repo: Path) -> list[Rule]:
    rules = []
    for path in sorted((repo / RULES_DIR).glob("*.cypher")):
        name, why, body = path.stem, "", []
        for line in path.read_text(encoding="utf-8").splitlines():
            stripped = line.strip()
            if stripped.lower().startswith("// rule:"):
                name = stripped.split(":", 1)[1].strip() or name
            elif stripped.lower().startswith("// why:"):
                why = stripped.split(":", 1)[1].strip()
            elif not stripped.startswith("//"):
                body.append(line)
        rules.append(Rule(name, why, "\n".join(body).strip(), f"{RULES_DIR}/{path.name}"))
    return rules


def run(db: Relate, rules: list[Rule]) -> list[Result]:
    """Each rule on its own: one that fails is reported and the others still run."""
    results = []
    for rule in rules:
        try:
            rows = db.read(rule.query)
        except RelateError as exc:
            results.append(Result(rule, error=str(exc)))
            continue
        results.append(Result(rule, [str(next(iter(r.values()), "")) for r in rows]))
    return results


def broken(results: list[Result]) -> list[Result]:
    return [r for r in results if r.items or r.error]


def format_rules(results: list[Result], shown: int = 10) -> str:
    if not results:
        return f"No rules in {RULES_DIR}/."
    bad = broken(results)
    out = [f"{len(results)} rule{'s' if len(results) != 1 else ''} in {RULES_DIR}/, "
           f"{len(bad)} broken (from the last bitabu build)."]
    for r in results:
        if r.error:
            out.append(f"\n- {r.rule.name} ({r.rule.file}): could not run: {r.error[:300]}")
        elif r.items:
            out.append(f"\n- {r.rule.name} ({r.rule.file}): {len(r.items)} broken")
            if r.rule.why:
                out.append(f"  why: {r.rule.why}")
            out += [f"  {item}" for item in r.items[:shown]]
            if len(r.items) > shown:
                out.append(f"  … and {len(r.items) - shown} more")
        else:
            out.append(f"\n- {r.rule.name}: holds")
    return "\n".join(out)
