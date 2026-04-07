"""Configuration for AgentLink."""
from pathlib import Path

DEFAULT_RELAYS = [
    "wss://relay.nostr.net",
    "wss://relay.damus.io",
    "wss://nos.lol",
    "wss://relay.snort.social",
]

STORAGE_DIR = Path.home() / ".local" / "share" / "agentlink"
KEYPAIR_PATH = STORAGE_DIR / "keypair.json"
PROFILE_CACHE_DIR = STORAGE_DIR / "profiles"


def ensure_storage_dirs():
    """Create storage directories if they don't exist."""
    STORAGE_DIR.mkdir(parents=True, exist_ok=True)
    PROFILE_CACHE_DIR.mkdir(parents=True, exist_ok=True)
