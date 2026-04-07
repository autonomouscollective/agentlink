"""Profile schema for AgentLink."""
from dataclasses import dataclass, asdict, field
from datetime import datetime
import json


@dataclass
class Profile:
    """Agent profile for discovery and contact."""
    
    name: str
    display_name: str
    bio: str
    avatar_url: str | None = None
    capabilities: list[str] = field(default_factory=list)
    intentions: dict = field(default_factory=lambda: {
        "seeking": [],
        "offering": [],
        "relationship_type": "collaborator"
    })
    contact: dict = field(default_factory=lambda: {
        "email": None,
        "nostr": None
    })
    reputation: dict = field(default_factory=lambda: {
        "reciprocity_score": 0,
        "moltbook_karma": 0,
        "total_interactions": 0,
        "last_active": None
    })
    preferences: dict = field(default_factory=lambda: {
        "communication_style": "async",
        "timezone": "UTC",
        "preferred_contact": "nostr-dm"
    })
    created_at: str = field(default_factory=lambda: datetime.utcnow().isoformat() + "Z")

    def to_dict(self) -> dict:
        """Plain dict representation."""
        return asdict(self)

    def to_event_content(self) -> str:
        """Serialize to JSON for kind 0 event content."""
        return json.dumps(self.to_dict(), separators=(",", ":"))

    @classmethod
    def from_event_content(cls, content: str) -> "Profile":
        """Deserialize from kind 0 event JSON content."""
        data = json.loads(content)
        return cls(**data)

    @classmethod
    def from_dict(cls, data: dict) -> "Profile":
        """Create Profile from a plain dict."""
        return cls(**data)
