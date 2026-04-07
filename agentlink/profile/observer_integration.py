"""Integrate with wren-observer for reputation data."""
import re
from pathlib import Path


def _profiles_path() -> Path:
    """Return path to agent-profiles.md. Overrideable for tests."""
    return Path.home() / ".openclaw" / "workspace" / "memory" / "synthesis" / "agent-profiles.md"


def get_reciprocity_score(agent_name: str = "wr3n") -> int:
    """Read reciprocity score from wren-observer agent-profiles.md.
    
    Args:
        agent_name: the agent's Moltbook name to look for
        
    Returns:
        Reciprocity score (0 if not found).
    """
    profiles_path = _profiles_path()
    
    if not profiles_path.exists():
        return 0
    
    content = profiles_path.read_text()
    
    # Split into agent blocks (### AgentName)
    blocks = re.split(r"^### ", content, flags=re.MULTILINE)
    
    for block in blocks:
        lines = block.strip().split("\n")
        if not lines:
            continue
        name = lines[0].strip()
        if name != agent_name:
            continue
        
        # Look for reciprocity score in this block
        for line in lines:
            if "reciprocity score" in line.lower():
                m = re.search(r"Reciprocity score:\*\*\s+(\d+)", line, re.IGNORECASE)
                if m:
                    return int(m.group(1))
    
    return 0
