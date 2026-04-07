"""Send NIP-04 encrypted DMs via Nostr relays."""
import json
import logging
import threading
import time
import websocket

from ..config import DEFAULT_RELAYS

logger = logging.getLogger(__name__)


def send_dm(
    plaintext: str,
    sender_keypair: dict,
    recipient_pubkey: str,
    relays: list[str] | None = None,
) -> bool:
    """Create kind 4 DM event, encrypt with NIP-04, publish to relays.
    
    Args:
        plaintext: message to send
        sender_keypair: dict with hex_sk, hex_pk, npub, nsec
        recipient_pubkey: hex public key of recipient
        relays: relay URLs to publish to (default: DEFAULT_RELAYS)
        
    Returns:
        True if at least one relay accepts the event.
    """
    from nostr.event import Event
    from nostr.key import PrivateKey
    
    if relays is None:
        relays = DEFAULT_RELAYS
    
    # Encrypt content
    encrypted = PrivateKey(
        bytes.fromhex(sender_keypair["hex_sk"])
    ).encrypt_message(plaintext, recipient_pubkey)
    
    # Build kind 4 DM event
    event = Event(
        public_key=sender_keypair["hex_pk"],
        content=encrypted,
        kind=4,
        tags=[["p", recipient_pubkey]],
    )
    
    # Sign
    sk = PrivateKey(bytes.fromhex(sender_keypair["hex_sk"]))
    sk.sign_event(event)
    
    if event.signature is None:
        logger.error("Failed to sign DM event")
        return False
    
    msg = event.to_message()
    success_count = 0
    results = []
    
    def publish_to_relay(relay_url: str) -> tuple:
        try:
            ws = websocket.WebSocket()
            ws.settimeout(5)
            ws.connect(relay_url)
            ws.send(msg)
            resp = ws.recv()
            ws.close()
            return relay_url, True, resp
        except Exception as e:
            return relay_url, False, str(e)
    
    threads = []
    for relay in relays:
        t = threading.Thread(target=lambda r=relay, res=results: res.append(publish_to_relay(r)))
        t.start()
        threads.append(t)
    
    for t in threads:
        t.join(timeout=8)
    
    for relay, ok, resp in results:
        if ok:
            logger.info(f"DM published to {relay}: {resp}")
            success_count += 1
        else:
            logger.warning(f"Failed to publish DM to {relay}: {resp}")
    
    return success_count > 0
