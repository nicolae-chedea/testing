"""Make the keyword libraries and the scripts importable from the unit tests."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
for folder in ("libraries", "scripts"):
    sys.path.insert(0, str(ROOT / folder))
