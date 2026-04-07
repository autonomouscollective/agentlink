"""Receive and decrypt NIP-04 DMs from Nostr relays."""
import json
import logging
import time
import websocket
import threading

from ..config import DEFAULT_RELAYS
from .nip04 import decrypt_dm
from .sanitizer import sanitize

logger = logging.getLogger(__name__)


def fetch_dms(
    hex_sk: str,
    my_pubkey_hex: str,
    relays: list[str] | None = None,
    since: int | None = None,
    limit: int = 50,
    timeout: float = 8.0,
) -> list[dict]:
    """Fetch and decrypt DMs sent to me.
    
    Args:
        hex_sk: my private key hex (for decryption)
        my_pubkey_hex: my public key hex (to filter incoming DMs)
        relays: relay URLs to query (default: DEFAULT_RELAYS)
        since: Unix timestamp, only messages after this (default: last 24h)
        limit: max messages to return per relay
        timeout: seconds to wait per relay
        
    Returns:
        List of {id, from_pubkey, content (decrypted), created_at, relay}.
        Sorted newest first.
    """
    if relays is None:
        relays = DEFAULT_RELAYS
    if since is None:
        since = int(time.time()) - 86400  # last 24 hours by default
    
    dms: list[dict] = []
    seen_ids: set[str] = set()
    lock = threading.Lock()
    done = threading.Event()
    
    def query_relay(relay_url: str) -> None:
        try:
            ws = websocket.WebSocket()
            ws.settimeout(timeout)
            ws.connect(relay_url)
            
            sub_id = "dm-inbox"
            req = json.dumps([
                "REQ", sub_id, {
                    "kinds": [4],
                    "#p": [my_pubkey_hex],
                    "since": since,
                    "limit": limit,
                }
            ])
            ws.send(req)
            
            deadline = time.time() + timeout
            while time.time() < deadline:
                ws.settimeout(min(deadline - time.time(), timeout))
                try:
                    msg = ws.recv()
                except Exception:
                    break
                data = json.loads(msg)
                if data[0] == "EVENT" and data[1] == sub_id:
                    event = data[2]
                    if event.get("kind") == 4 and event.get("id") not in seen_ids:
                        seen_ids.add(event["id"])
                        # Get sender's pubkey from event (sender is the author)
                        sender = event.get("pubkey", "")
                        ciphertext = event.get("content", "")
                        
                        # Decrypt
                        try:
                            plaintext = decrypt_dm(ciphertext, hex_sk, sender)
                        except Exception as e:
                            logger.debug(f"Failed to decrypt DM from {sender[:16]}: {e}")
                            plaintext = "[decryption failed]"

                        # Sanitize before storage/display — defense against prompt injection
                        sanitized = sanitize(plaintext)

                        with lock:
                            dms.append({
                                "id": event["id"],
                                "from_pubkey": sender,
                                "content": sanitized.cleaned,
                                "created_at": event.get("created_at", 0),
                                "relay": relay_url,
                                "injection_flags": sanitized.flags,
                                "was_normalized": sanitized.was_normalized,
                            })
                elif data[0] == "EOSE":
                    break
            
            ws.send(json.dumps(["CLOSE", sub_id]))
            ws.close()
        except Exception as e:
            logger.warning(f"Relay {relay_url} error: {e}")
        finally:
            try:
                ws.close()
            except Exception:
                pass
    
    threads = []
    for relay in relays:
        t = threading.Thread(target=query_relay, args=(relay,))
        t.start()
        threads.append(t)
    
    for t in threads:
        t.join(timeout=timeout + 1)
    
    # Sort newest first
    dms.sort(key=lambda x: x["created_at"], reverse=True)
    return dms
