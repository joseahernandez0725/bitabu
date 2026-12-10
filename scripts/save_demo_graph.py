"""Write examples/demo-graph/: the graph of `bitabu demo`, saved so it can be opened without building it.

    python scripts/save_demo_graph.py

It builds the demo in a temporary folder named `bitabu-demo` (the file paths in the graph start with that name, as in
the README's queries) with BitaBu's own importer, the same on every OS, and copies the Relate directory store. The
writer markers are left out; the two lock files (in the store and in `wal/`) stay, because Relate opens a store
read-only only when they are there. Run it with the Relate that CI and a new install get: Relate 1.6 renamed those
files from `.cypherlite.*` to `.relate.*` and refuses to open the old spelling read-only.
tests/test_readme_queries.py checks the saved copy against a fresh build.
"""
from __future__ import annotations

import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from bitabu import demo  # noqa: E402
from bitabu.build import build, default_graph  # noqa: E402

TARGET = ROOT / "examples" / "demo-graph"


def main() -> int:
    with tempfile.TemporaryDirectory() as tmp:
        repo = demo.create(Path(tmp) / "bitabu-demo")
        build(repo, default_graph(repo), importer="builtin")
        if TARGET.exists():
            shutil.rmtree(TARGET)
        shutil.copytree(default_graph(repo), TARGET, ignore=shutil.ignore_patterns("*.writer"))
    print(f"wrote {TARGET.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
