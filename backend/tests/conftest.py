"""Stop with one clear sentence when the data submodule is missing, not with 50 failures."""

from pathlib import Path

import pytest


def pytest_sessionstart(session):
    if not (Path(__file__).resolve().parents[2] / 'shared_data' / 'README.md').is_file():
        pytest.exit('shared_data/ is empty. Run: git submodule update --init', returncode=2)
