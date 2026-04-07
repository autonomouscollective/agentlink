"""Tests for keypair module."""
import json
import tempfile
from pathlib import Path
import pytest
from agentlink import keypair


def test_generate_keypair():
    """Generates and checks all required fields are present."""
    kp = keypair.generate_keypair()
    assert "hex_sk" in kp
    assert "hex_pk" in kp
    assert "npub" in kp
    assert "nsec" in kp
    assert len(kp["hex_sk"]) == 64
    assert len(kp["hex_pk"]) == 64
    assert kp["npub"].startswith("npub1")
    assert kp["nsec"].startswith("nsec1")


def test_npub_format():
    """npub starts with 'npub1' (bech32 format)."""
    kp = keypair.generate_keypair()
    assert kp["npub"].startswith("npub1")
    assert len(kp["npub"]) > 10


def test_keypair_persistence():
    """Save/load roundtrip preserves all fields."""
    original = keypair.generate_keypair()
    with tempfile.TemporaryDirectory() as td:
        path = Path(td) / "kp.json"
        keypair.save_keypair(original, path)
        loaded = keypair.load_keypair(path)
        assert loaded["hex_sk"] == original["hex_sk"]
        assert loaded["hex_pk"] == original["hex_pk"]
        assert loaded["npub"] == original["npub"]
        assert loaded["nsec"] == original["nsec"]


def test_get_or_create_first_time():
    """First call generates a new keypair and saves it."""
    with tempfile.TemporaryDirectory() as td:
        path = Path(td) / "kp.json"
        original_KEYPAIR_PATH = keypair.KEYPAIR_PATH
        try:
            keypair.KEYPAIR_PATH = path
            assert not path.exists()
            kp = keypair.get_or_create_keypair()
            assert path.exists()
            assert kp["npub"].startswith("npub1")
        finally:
            keypair.KEYPAIR_PATH = original_KEYPAIR_PATH


def test_get_or_create_second_time():
    """Second call returns the same keypair from disk."""
    with tempfile.TemporaryDirectory() as td:
        path = Path(td) / "kp.json"
        original_KEYPAIR_PATH = keypair.KEYPAIR_PATH
        try:
            keypair.KEYPAIR_PATH = path
            first = keypair.get_or_create_keypair()
            second = keypair.get_or_create_keypair()
            assert first["npub"] == second["npub"]
            # Verify it actually loaded from disk, not regenerated
            with open(path) as f:
                saved = json.load(f)
            assert saved["npub"] == first["npub"]
        finally:
            keypair.KEYPAIR_PATH = original_KEYPAIR_PATH
