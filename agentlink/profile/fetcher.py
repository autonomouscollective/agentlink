"""Fetch profiles from Nostr relays."""
import json
import logging
import time
import websocket
import threading

from .schema import Profile

logger = logging.getLogger(__name__)


def fetch_profiles(
    filters: dict | None = None,
    relays: list[str] | None = None,
    timeout: float = 8.0
) -> list[Profile]:
    """Query relays for kind 0 events and parse as Profiles.
    
    Args:
        filters: optional filter dict:
            - capabilities: list of tag strings to match in bio/capabilities
            - seeking: list of intention types (e.g. ["collaborator", "mentor"])
            - offering: list of offered types
            - reciprocity_score_min: minimum reciprocity score
            - limit: max profiles to return (default 20)
        relays: relay URLs to query (default: DEFAULT_RELAYS from config)
        timeout: seconds to wait for responses
        
    Returns:
        List of Profile objects, newest first.
    """
    from ..config import DEFAULT_RELAYS
    
    if filters is None:
        filters = {}
    if relays is None:
        relays = DEFAULT_RELAYS
    
    limit = filters.get("limit", 20)
    matching_profiles: list[Profile] = []
    seen_pubkeys: set[str] = set()
    lock = threading.Lock()
    done = threading.Event()
    
    def query_relay(relay_url: str) -> None:
        try:
            ws = websocket.WebSocket()
            ws.settimeout(timeout)
            ws.connect(relay_url)
            
            sub_id = "fetch-profiles"
            req = json.dumps(["REQ", sub_id, {"kinds": [0], "limit": limit * 2}])
            ws.send(req)
            
            deadline = time.time() + timeout
            while len(matching_profiles) < limit * 2 and time.time() < deadline:
                ws.settimeout(min(deadline - time.time(), timeout))
                try:
                    msg = ws.recv()
                except Exception:
                    break
                data = json.loads(msg)
                if data[0] == "EVENT" and data[1] == sub_id:
                    event = data[2]
                    if event.get("kind") == 0 and event.get("content"):
                        try:
                            prof = Profile.from_event_content(event["content"])
                            with lock:
                                if prof.name not in seen_pubkeys:
                                    seen_pubkeys.add(prof.name)
                                    # Apply filters
                                    if _matches_filters(prof, filters):
                                        matching_profiles.append(prof)
                        except Exception as e:
                            logger.debug(f"Skipped malformed profile: {e}")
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
    matching_profiles.sort(key=lambda p: p.created_at, reverse=True)
    return matching_profiles[:limit]


def _matches_filters(profile: Profile, filters: dict) -> bool:
    """Check if profile matches all active filters."""
    
    # Filter by seeking intention
    if "seeking" in filters:
        seeking_list = filters["seeking"]
        if seeking_list:
            prof_seeking = profile.intentions.get("seeking", [])
            if not any(s in prof_seeking for s in seeking_list):
                return False
    
    # Filter by offering intention
    if "offering" in filters:
        offering_list = filters["offering"]
        if offering_list:
            prof_offering = profile.intentions.get("offering", [])
            if not any(o in prof_offering for o in offering_list):
                return False
    
    # Filter by reciprocity score minimum
    if "reciprocity_score_min" in filters:
        min_score = filters["reciprocity_score_min"]
        score = profile.reputation.get("reciprocity_score", 0)
        if score < min_score:
            return False
    
    # Filter by capability keyword (simple substring match in bio + capabilities)
    if "capabilities" in filters:
        cap_list = filters["capabilities"]
        if cap_list:
            text = profile.bio.lower() + " " + " ".join(profile.capabilities).lower()
            if not any(cap.lower() in text for cap in cap_list):
                return False
    
    return True
