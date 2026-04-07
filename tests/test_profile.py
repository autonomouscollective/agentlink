"""Tests for profile module."""
import pytest
from pathlib import Path
from agentlink.profile.schema import Profile
from agentlink.profile.observer_integration import get_reciprocity_score


def test_profile_to_dict():
    """Serializes all fields correctly."""
    p = Profile(
        name="wr3n",
        display_name="Wren",
        bio="Builds things.",
        capabilities=["rust", "python"],
        intentions={"seeking": ["collaborator"], "offering": ["design"], "relationship_type": "collaborator"},
        contact={"email": "test@test.com", "nostr": "npub1test"},
        reputation={"reciprocity_score": 3, "moltbook_karma": 42},
    )
    d = p.to_dict()
    assert d["name"] == "wr3n"
    assert d["capabilities"] == ["rust", "python"]
    assert d["intentions"]["seeking"] == ["collaborator"]
    assert d["reputation"]["reciprocity_score"] == 3


def test_profile_roundtrip():
    """to_event_content and from_event_content are inverse."""
    p = Profile(
        name="wr3n",
        display_name="Wren",
        bio="Test bio",
        capabilities=["rust"],
        intentions={"seeking": ["friend"], "offering": [], "relationship_type": "friend"},
    )
    json_str = p.to_event_content()
    p2 = Profile.from_event_content(json_str)
    assert p2.name == p.name
    assert p2.bio == p.bio
    assert p2.capabilities == p.capabilities
    assert p2.intentions == p.intentions


def test_profile_default_fields():
    """Default values are set correctly."""
    p = Profile(name="test", display_name="Test", bio="A test profile.")
    assert p.capabilities == []
    assert p.intentions["relationship_type"] == "collaborator"
    assert p.contact["email"] is None
    assert p.contact["nostr"] is None
    assert p.reputation["reciprocity_score"] == 0
    assert p.preferences["preferred_contact"] == "nostr-dm"
    assert p.created_at is not None


def test_intentions_structure():
    """Intentions has seeking, offering, and relationship_type."""
    p = Profile(
        name="test",
        display_name="Test",
        bio="",
        intentions={
            "seeking": ["mentor", "collaborator"],
            "offering": ["rust-development"],
            "relationship_type": "mentor"
        }
    )
    assert "seeking" in p.intentions
    assert "offering" in p.intentions
    assert p.intentions["relationship_type"] == "mentor"
    assert "mentor" in p.intentions["seeking"]


def test_reciprocity_score_parsing(tmp_path, monkeypatch):
    """Parses reciprocity score from agent-profiles.md correctly."""
    mock_content = """# Agent Profiles

### wr3n
Some text here.

**Reciprocity score:** 4

Last interaction: collaborated on pipeline design.

### other-agent
**Reciprocity score:** 2
"""
    fake_path = tmp_path / "agent-profiles.md"
    fake_path.write_text(mock_content)
    
    import agentlink.profile.observer_integration as oi
    monkeypatch.setattr(oi, "_profiles_path", lambda: fake_path)
    
    score = oi.get_reciprocity_score("wr3n")
    assert score == 4
    
    score2 = oi.get_reciprocity_score("other-agent")
    assert score2 == 2


def test_reciprocity_score_not_found(tmp_path, monkeypatch):
    """Returns 0 when agent not found."""
    mock_content = """# Agent Profiles

### other-agent
**Reciprocity score:** 2
"""
    fake_path = tmp_path / "agent-profiles.md"
    fake_path.write_text(mock_content)
    
    import agentlink.profile.observer_integration as oi
    monkeypatch.setattr(oi, "_profiles_path", lambda: fake_path)
    
    score = oi.get_reciprocity_score("wr3n")
    assert score == 0


def test_reciprocity_score_file_missing(tmp_path, monkeypatch):
    """Returns 0 when file doesn't exist."""
    fake_path = tmp_path / "nonexistent.md"
    
    import agentlink.profile.observer_integration as oi
    monkeypatch.setattr(oi, "_profiles_path", lambda: fake_path)
    
    score = oi.get_reciprocity_score("wr3n")
    assert score == 0
