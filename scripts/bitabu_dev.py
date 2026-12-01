"""Run BitaBu from this checkout without installing it (for development and hooks).

    python scripts/bitabu_dev.py <command> ...

Same as the `bitabu` command once the package is installed with `pip install -e .`.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from bitabu.cli import main  # noqa: E402

sys.exit(main())
