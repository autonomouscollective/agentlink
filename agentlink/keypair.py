"""Keypair generation and persistence using secp256k1 via nostr."""
import json
from pathlib import Path
from nostr.key import PrivateKey

from .config import KEYPAIR_PATH, ensure_storage_dirs


def generate_keypair() -> dict:
    """Generate a new secp256k1 keypair.
    
    Returns dict with:
      - hex_sk: private key hex
      - hex_pk: public key hex  
      - npub: public key in bech32 format
      - nsec: private key in bech32 format
    """
    pk = PrivateKey()
    return {
        "hex_sk": pk.hex(),
        "hex_pk": pk.public_key.hex(),
        "npub": pk.public_key.bech32(),
        "nsec": pk.bech32(),
    }


def save_keypair(keypair: dict, path: Path | str) -> None:
    """Persist keypair to JSON file."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w") as f:
        json.dump(keypair, f, indent=2)


def load_keypair(path: Path | str) -> dict:
    """Load keypair from JSON file."""
    path = Path(path)
    with open(path) as f:
        return json.load(f)


def get_or_create_keypair() -> dict:
    """Load existing keypair or generate a new one.
    
    On first run: generates, saves, and returns.
    On subsequent runs: loads from disk.
    """
    ensure_storage_dirs()
    
    if KEYPAIR_PATH.exists():
        return load_keypair(KEYPAIR_PATH)
    
    kp = generate_keypair()
    save_keypair(kp, KEYPAIR_PATH)
    return kp


def ensure_storage_dirs() -> None:
    """Create storage directories if they don't exist."""
    from .config import STORAGE_DIR, PROFILE_CACHE_DIR
    STORAGE_DIR.mkdir(parents=True, exist_ok=True)
    PROFILE_CACHE_DIR.mkdir(parents=True, exist_ok=True)
