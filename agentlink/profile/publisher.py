"""Publish profiles to Nostr relays."""
import json
import logging
import time
import websocket
import threading

from .schema import Profile

logger = logging.getLogger(__name__)


def publish_profile(profile: Profile, keypair: dict, relays: list[str]) -> bool:
    """Create kind 0 event with profile JSON, sign, and publish to relays.
    
    Args:
        profile: Profile object to publish
        keypair: dict with hex_sk, hex_pk, npub, nsec
        relays: list of relay WebSocket URLs
        
    Returns:
        True if at least one relay accepts the event.
    """
    from nostr.event import Event
    from nostr.key import PrivateKey
    
    # Build the event
    event = Event(
        public_key=keypair["hex_pk"],
        content=profile.to_event_content(),
        kind=0,  # kind 0 = metadata
    )
    
    # Sign with private key
    sk = PrivateKey(bytes.fromhex(keypair["hex_sk"]))
    sk.sign_event(event)
    
    if event.signature is None:
        logger.error("Failed to sign event")
        return False
    
    if not event.verify():
        logger.error("Event signature verification failed")
        return False
    
    msg = event.to_message()
    success_count = 0
    errors = []
    
    def publish_to_relay(relay_url: str) -> tuple:
        try:
            ws = websocket.WebSocket()
            ws.settimeout(5)
            ws.connect(relay_url)
            ws.send(msg)
            # Read response
            resp = ws.recv()
            ws.close()
            return relay_url, True, resp
        except Exception as e:
            return relay_url, False, str(e)
    
    threads = []
    results = []
    
    for relay in relays:
        t = threading.Thread(target=lambda r=relay, res=results: res.append(publish_to_relay(r)))
        t.start()
        threads.append(t)
    
    for t in threads:
        t.join(timeout=8)
    
    for relay, ok, resp in results:
        if ok:
            logger.info(f"Published to {relay}: {resp}")
            success_count += 1
        else:
            logger.warning(f"Failed to publish to {relay}: {resp}")
    
    return success_count > 0
