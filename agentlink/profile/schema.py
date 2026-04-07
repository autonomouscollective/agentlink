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
    # Accept extra fields from standard Nostr NIP-05 profiles (nip05, about, picture, etc.)
    _extra: dict = field(default_factory=dict, repr=False)
    
    def __post_init__(self, **kwargs):
        # Capture extra fields not in our schema
        for key, val in kwargs.items():
            if key not in ["name", "display_name", "bio", "avatar_url", "capabilities",
                          "intentions", "contact", "reputation", "preferences", "created_at"]:
                self._extra[key] = val
    
    @classmethod
    def from_event_content(cls, content: str) -> "Profile":
        """Deserialize from kind 0 event JSON content.
        
        Handles both our extended schema and standard NIP-05 Nostr profiles.
        """
        data = json.loads(content)
        
        # Extract our extended fields
        capabilities = data.pop("capabilities", [])
        intentions = data.pop("intentions", {})
        contact = data.pop("contact", {})
        reputation = data.pop("reputation", {})
        preferences = data.pop("preferences", {})
        created_at = data.pop("created_at", "")
        avatar_url = data.pop("avatar_url", None)
        
        # Build required fields with fallbacks
        name = data.pop("name", data.get("preferred_username", "unknown"))
        display_name = data.pop("display_name", data.pop("displayName", name))
        bio = data.pop("bio", data.pop("about", ""))
        
        # Remaining fields go to _extra
        extra = dict(data)
        
        return cls(
            name=name,
            display_name=display_name,
            bio=bio,
            avatar_url=avatar_url,
            capabilities=capabilities,
            intentions=intentions,
            contact=contact,
            reputation=reputation,
            preferences=preferences,
            created_at=created_at,
            _extra=extra,
        )

    def to_dict(self) -> dict:
        """Plain dict including our extended fields."""
        d = asdict(self)
        d.pop("_extra", None)
        return d

    def to_event_content(self) -> str:
        """Serialize to JSON for kind 0 event content."""
        return json.dumps(self.to_dict(), separators=(",", ":"))

    @classmethod
    def from_dict(cls, data: dict) -> "Profile":
        """Create Profile from a plain dict."""
        return cls(**data)
