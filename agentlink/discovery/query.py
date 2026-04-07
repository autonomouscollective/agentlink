"""Discovery query interface — fetch profiles from relays and rank by match."""
from ..profile.schema import Profile
from ..profile.fetcher import fetch_profiles
from .matcher import match_score


def discover(
    my_profile: Profile,
    filters: dict | None = None,
    limit: int = 20,
) -> list[tuple[Profile, float]]:
    """Fetch profiles from relays, score against my profile, return ranked results.
    
    Args:
        my_profile: my Profile to match against
        filters: passed to fetcher (seeking, offering, capabilities, 
                 reciprocity_score_min, limit)
        limit: max results to return
        
    Returns:
        List of (profile, score) tuples, sorted by score descending.
        Empty list if no profiles found.
    """
    if filters is None:
        filters = {}
    
    # Don't match against yourself
    my_pubkey = my_profile.contact.get("nostr", "")
    
    # Fetch matching profiles from relays
    relay_filters = {k: v for k, v in filters.items() if k != "limit"}
    relay_filters["limit"] = limit * 3  # over-fetch since some won't match
    
    try:
        profiles = fetch_profiles(filters=relay_filters)
    except Exception:
        return []

    scored = []
    for prof in profiles:
        # Skip self
        if prof.contact.get("nostr") == my_pubkey:
            continue
        
        score = match_score(my_profile, prof)
        scored.append((prof, score))

    # Sort by score descending
    scored.sort(key=lambda x: x[1], reverse=True)
    return scored[:limit]
