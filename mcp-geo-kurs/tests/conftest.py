"""Import roots for the tests: the package itself and the API's sparql_guard.py,
which the image copies next to the package at build time."""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE.parent.parent / 'backend' / 'app'))
