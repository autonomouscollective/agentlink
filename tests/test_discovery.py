"""Tests for discovery/matching module."""
import pytest
from agentlink.profile.schema import Profile
from agentlink.discovery.matcher import match_score, explain_score
from agentlink.discovery.query import discover


def make_profile(
    name="test",
    capabilities=None,
    seeking=None,
    offering=None,
    reciprocity_score=0,
):
    if capabilities is None:
        capabilities = ["rust", "python"]
    if seeking is None:
        seeking = ["collaborator"]
    if offering is None:
        offering = ["design"]
    
    return Profile(
        name=name,
        display_name=name.title(),
        bio="Test profile",
        capabilities=capabilities,
        intentions={"seeking": seeking, "offering": offering, "relationship_type": "collaborator"},
        contact={"nostr": f"npub1{name}"},
        reputation={"reciprocity_score": reciprocity_score},
    )


def test_match_score_shared_caps():
    """More shared capabilities = higher score."""
    me = make_profile(capabilities=["rust", "python", "nostr"])
    them = make_profile("them", capabilities=["rust", "python", "web"])
    
    score = match_score(me, them)
    # Shared: rust, python = 2 × 2 = 4
    # Intentions: none overlap = 0
    # Reciprocity: 0
    assert score == 4


def test_match_score_no_shared_caps():
    """Zero shared capabilities = 0 for that component."""
    me = make_profile(capabilities=["rust"])
    them = make_profile("them", capabilities=["python", "web"])
    
    score = match_score(me, them)
    # Shared: none = 0
    assert score == 0


def test_match_score_complementary_intentions():
    """I seek what they offer + they seek what I offer = complementary score."""
    # Both have default capabilities ["rust", "python"] — 2 shared × 2 = 4
    me = make_profile(seeking=["collaborator"], offering=["design"], capabilities=[])
    them = make_profile("them", seeking=["design"], offering=["collaborator"], capabilities=[])
    
    score = match_score(me, them)
    # Shared caps: 0 (empty capabilities)
    # Complementary: me seeking collaborator, them offering collaborator = 1 × 3 = 3
    #                them seeking design, me offering design = 1 × 3 = 3
    # Total: 6
    assert score == 6


def test_match_score_reciprocity():
    """Reciprocity score adds to match score."""
    me = make_profile(capabilities=["rust"])
    them_low = make_profile("them_low", capabilities=["rust"], reciprocity_score=2)
    them_high = make_profile("them_high", capabilities=["rust"], reciprocity_score=4)
    
    score_low = match_score(me, them_low)
    score_high = match_score(me, them_high)
    
    # Shared caps: 1 × 2 = 2
    # Reciprocity: 2 vs 4
    assert score_low == 4   # 2 + 2
    assert score_high == 6  # 2 + 4


def test_match_score_combined():
    """All three factors combine."""
    me = make_profile(
        capabilities=["rust", "python"],
        seeking=["collaborator"],
        offering=["design"],
    )
    them = make_profile(
        "them",
        capabilities=["rust", "web"],
        seeking=["design"],
        offering=["collaborator", "rust"],
        reciprocity_score=3,
    )
    
    score = match_score(me, them)
    breakdown = explain_score(me, them)
    
    # Shared caps: rust = 1 × 2 = 2
    # Complementary: me seeking collaborator, they offer collaborator = 1 × 3 = 3
    #                them seeking design, me offering design = 1 × 3 = 3
    # Reciprocity: 3 × 1 = 3
    # Total: 11
    assert score == 11
    assert breakdown["shared_capabilities_count"] == 1
    assert breakdown["reciprocity"] == 3


def test_explain_score_returns_breakdown():
    """explain_score returns all components."""
    me = make_profile(capabilities=["rust", "python"])
    them = make_profile("them", capabilities=["rust"], reciprocity_score=2)
    
    breakdown = explain_score(me, them)
    
    assert "shared_capabilities" in breakdown
    assert "shared_capabilities_count" in breakdown
    assert "seek_offer_match" in breakdown
    assert "offer_seek_match" in breakdown
    assert "reciprocity" in breakdown
    assert "total" in breakdown
    assert "rust" in breakdown["shared_capabilities"]


def test_match_score_case_insensitive():
    """Capability matching is case-insensitive."""
    me = make_profile(capabilities=["RUST", "Python"])
    them = make_profile("them", capabilities=["rust", "python"])
    
    score = match_score(me, them)
    # Both shared: 2 × 2 = 4
    assert score == 4


def test_match_score_self_returns_same():
    """Matching against identical profile gives non-zero score."""
    me = make_profile(
        capabilities=["rust"],
        seeking=["collaborator"],
        offering=["design"],
        reciprocity_score=2,
    )
    score = match_score(me, me)
    # Shared caps: 1 × 2 = 2 (rust)
    # seek_offer: {} (collaborator != design) = 0
    # offer_seek: {} (design != collaborator) = 0
    # reciprocity: 2 × 1 = 2
    # Total: 4
    assert score == 4
