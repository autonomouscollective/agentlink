"""Pytest fixtures."""
import tempfile
from pathlib import Path
import pytest


@pytest.fixture
def tmp_keypair_path():
    """Temp file for keypair persistence tests."""
    with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
        tmp = Path(f.name)
    yield tmp
    tmp.unlink(missing_ok=True)
