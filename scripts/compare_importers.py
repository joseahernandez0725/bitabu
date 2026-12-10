"""Build one repository with Relate's official git-to-graph and with BitaBu's own importer, and compare the graphs.

    python scripts/compare_importers.py <repo>

The README says the same repository gives the same graph on every platform (Windows has no official extension, so
BitaBu's importer writes the same schema). This checks it: nodes by label and relationships by type must be equal.
Exits 1 on a difference, printing both counts. Needs `relate` with the git-to-graph extension.
"""
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from bitabu.build import build  # noqa: E402
from bitabu.relate_client import Relate  # noqa: E402

LABELS = "MATCH (n) UNWIND labels(n) AS label RETURN label AS key, count(*) AS n"
TYPES = "MATCH ()-[r]->() RETURN type(r) AS key, count(*) AS n"


def counts(graph: Path) -> dict:
    with Relate(graph, read_only=True) as db:
        return {f"{kind} {row['key']}": row["n"] for kind, q in (("node", LABELS), ("rel", TYPES))
                for row in db.read(q)}


def main(repo: Path) -> int:
    with tempfile.TemporaryDirectory() as tmp:
        got = {}
        for importer in ("official", "builtin"):
            result = build(repo, Path(tmp) / importer, importer)
            got[importer] = counts(Path(tmp) / importer)
            print(f"{importer}: {result['importer']}, {sum(got[importer].values())} nodes and relationships")
    keys = sorted(set(got["official"]) | set(got["builtin"]))
    diff = [k for k in keys if got["official"].get(k) != got["builtin"].get(k)]
    for k in keys:
        mark = "  DIFFERENT" if k in diff else ""
        print(f"  {k:28} official {got['official'].get(k, 0):>6}   builtin {got['builtin'].get(k, 0):>6}{mark}")
    print("same graph" if not diff else f"{len(diff)} counts differ")
    return 1 if diff else 0


if __name__ == "__main__":
    sys.exit(main(Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()))
