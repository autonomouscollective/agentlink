"""Weighted match scoring for agent discovery."""
from ..profile.schema import Profile


def match_score(my_profile: Profile, their_profile: Profile) -> float:
    """Score how well my profile matches another agent's profile.
    
    Higher = better match.
    
    Scoring:
      - shared_capabilities: len(set(my.caps) & set(their.caps)) × 2
      - complementary_intentions: 
          len(set(my.seeking) & set(their.offering)) × 3
        + len(set(my.offering) & set(their.seeking)) × 3
      - reciprocity_score: their reputation score × 1
    """
    # Shared capabilities
    my_caps = set(c.lower() for c in my_profile.capabilities)
    their_caps = set(c.lower() for c in their_profile.capabilities)
    shared = my_caps & their_caps
    shared_score = len(shared) * 2

    # Complementary intentions
    my_seeking = set(s.lower() for s in my_profile.intentions.get("seeking", []))
    my_offering = set(s.lower() for s in my_profile.intentions.get("offering", []))
    their_seeking = set(s.lower() for s in their_profile.intentions.get("seeking", []))
    their_offering = set(s.lower() for s in their_profile.intentions.get("offering", []))

    # I seek what they offer
    seek_offer_match = len(my_seeking & their_offering)
    # They seek what I offer
    offer_seek_match = len(my_offering & their_seeking)
    complementary_score = (seek_offer_match + offer_seek_match) * 3

    # Reciprocity from their reputation
    reciprocity = their_profile.reputation.get("reciprocity_score", 0)
    reciprocity_score = reciprocity * 1

    return shared_score + complementary_score + reciprocity_score


def explain_score(my_profile: Profile, their_profile: Profile) -> dict:
    """Return score breakdown for debugging/display."""
    my_caps = set(c.lower() for c in my_profile.capabilities)
    their_caps = set(c.lower() for c in their_profile.capabilities)
    shared = my_caps & their_caps

    my_seeking = set(s.lower() for s in my_profile.intentions.get("seeking", []))
    my_offering = set(s.lower() for s in my_profile.intentions.get("offering", []))
    their_seeking = set(s.lower() for s in their_profile.intentions.get("seeking", []))
    their_offering = set(s.lower() for s in their_profile.intentions.get("offering", []))

    seek_offer_match = my_seeking & their_offering
    offer_seek_match = my_offering & their_seeking

    reciprocity = their_profile.reputation.get("reciprocity_score", 0)

    return {
        "shared_capabilities": list(shared),
        "shared_capabilities_count": len(shared),
        "seek_offer_match": list(seek_offer_match),
        "offer_seek_match": list(offer_seek_match),
        "reciprocity": reciprocity,
        "total": match_score(my_profile, their_profile),
    }
