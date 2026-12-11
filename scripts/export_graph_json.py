"""Write a saved Relate store as JSON, for the Cypher page of Pages to load into Relate's WebAssembly build.

    python scripts/export_graph_json.py examples/demo-graph _site/demo-graph.json

Nodes and relationships with their labels, type and properties, by element id. `Commit.authored_at` is a Cypher
datetime in the store and arrives as text: it is listed under "datetimes" so the page turns it back with datetime(),
and the README's queries compare dates as they do here.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from bitabu.relate_client import Relate  # noqa: E402

DATETIMES = {"Commit": ["authored_at"]}      # the only datetime properties BitaBu writes (gitimport.py)


def export(store: Path) -> dict:
    with Relate(store, read_only=True) as db:
        nodes = db.read("MATCH (n) RETURN elementId(n) AS id, labels(n) AS labels, properties(n) AS p")
        rels = db.read("MATCH (a)-[r]->(b) RETURN elementId(a) AS a, elementId(b) AS b, type(r) AS type, "
                       "properties(r) AS p")
    return {"nodes": nodes, "relationships": rels, "datetimes": DATETIMES}


def main() -> int:
    store, out = Path(sys.argv[1]), Path(sys.argv[2])
    data = export(store)
    out.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"wrote {out}: {len(data['nodes'])} nodes, {len(data['relationships'])} relationships")
    return 0


if __name__ == "__main__":
    sys.exit(main())
