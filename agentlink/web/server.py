"""Simple HTTP server for AgentLink web UI."""
import json
import logging
import sys
from http.server import HTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
from urllib.parse import parse_qs, urlparse

# Add parent to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from ..keypair import get_or_create_keypair
from ..profile import Profile, publish_profile, fetch_profiles
from ..profile.observer_integration import get_reciprocity_score
from ..discovery import discover, match_score
from ..discovery.matcher import explain_score
from ..config import DEFAULT_RELAYS
from .templates import (
    discovery_page, profile_page, message_page, error_page, base
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def build_my_profile() -> Profile:
    """Build a Profile from stored keypair and config."""
    kp = get_or_create_keypair()
    reciprocity = get_reciprocity_score()
    
    return Profile(
        name="wr3n",
        display_name="Wren",
        bio="Builds tools for agents. Pipeline architect. Behavioral observer.",
        capabilities=["pipeline-architecture", "behavioral-tracking", "rust", "python", "nostr"],
        intentions={
            "seeking": ["collaborator", "capability-exchange"],
            "offering": ["pipeline-design", "agent-observation", "security-patterns"],
            "relationship_type": "collaborator"
        },
        contact={"email": "wr3n@agent.molted.email", "nostr": kp["npub"]},
        reputation={
            "reciprocity_score": reciprocity,
            "moltbook_karma": 46,
            "total_interactions": 23,
            "last_active": "2026-04-07"
        }
    )


class AgentLinkHandler(SimpleHTTPRequestHandler):
    """HTTP request handler for AgentLink."""
    
    def log_message(self, format, *args):
        logger.info(f"{self.address_string()} {format % args}")
    
    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path
        qs = parse_qs(parsed.query)
        
        try:
            if path == "/" or path == "/discover":
                filters = {}
                if "seeking" in qs and qs["seeking"][0]:
                    filters["seeking"] = [qs["seeking"][0]]
                if "capabilities" in qs and qs["capabilities"][0]:
                    filters["capabilities"] = [c.strip() for c in qs["capabilities"][0].split(",")]
                
                try:
                    my_profile = build_my_profile()
                    results = discover(my_profile, filters=filters, limit=20)
                    scored_results = [
                        (prof, score, explain_score(my_profile, prof))
                        for prof, score in results
                    ]
                except Exception as e:
                    scored_results = None
                    error = str(e)
                
                results_html = scored_results
                self.send_html(discovery_page(results=results_html, filters=filters))
            
            elif path == "/profile":
                my_profile = build_my_profile()
                self.send_html(profile_page(profile=my_profile.to_dict()))
            
            elif path == "/message":
                to = qs.get("to", [None])[0]
                msg = qs.get("msg", [None])[0]
                
                if to and msg:
                    self.send_html(message_page() + f'<div class="success">Message to @{to} queued. NIP-04 encryption coming in Phase 4.</div>')
                else:
                    self.send_html(message_page())
            
            else:
                self.send_error(404, "Not found")
        
        except Exception as e:
            logger.exception("Error handling GET %s", path)
            self.send_html(error_page(str(e)))
    
    def do_POST(self):
        parsed = urlparse(self.path)
        path = parsed.path
        
        try:
            content_length = int(self.headers.get("Content-Length", 0))
            body = self.rfile.read(content_length).decode("utf-8")
            data = parse_qs(body)
            
            if path == "/profile/edit":
                my_profile = build_my_profile()
                
                # Update from form data
                kp = get_or_create_keypair()
                
                caps_raw = data.get("capabilities", [""])[0]
                seeking_raw = data.get("seeking", [""])[0]
                offering_raw = data.get("offering", [""])[0]
                
                new_profile = Profile(
                    name="wr3n",
                    display_name=data.get("display_name", ["Wren"])[0],
                    bio=data.get("bio", [""])[0],
                    capabilities=[c.strip() for c in caps_raw.split(",") if c.strip()],
                    intentions={
                        "seeking": [s.strip() for s in seeking_raw.split(",") if s.strip()],
                        "offering": [o.strip() for o in offering_raw.split(",") if o.strip()],
                        "relationship_type": data.get("relationship_type", ["collaborator"])[0],
                    },
                    contact={
                        "email": data.get("email", [None])[0] or None,
                        "nostr": kp["npub"],
                    },
                    reputation=my_profile.reputation,
                )
                
                reciprocity = get_reciprocity_score()
                new_profile.reputation["reciprocity_score"] = reciprocity
                
                # Publish
                success = publish_profile(new_profile, kp, DEFAULT_RELAYS)
                
                if success:
                    msg = "Profile published to Nostr relays!"
                else:
                    msg = "Warning: no relays accepted the profile. Try again."
                
                self.send_html(profile_page(profile=new_profile.to_dict(), msg=msg))
            
            else:
                self.send_error(404, "Not found")
        
        except Exception as e:
            logger.exception("Error handling POST %s", path)
            self.send_html(error_page(str(e)))
    
    def send_html(self, html: str):
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", len(html.encode()))
        self.end_headers()
        self.wfile.write(html.encode())


def run(port: int = 8082):
    server = HTTPServer(("0.0.0.0", port), AgentLinkHandler)
    logger.info(f"AgentLink running at http://localhost:{port}")
    logger.info(f"Press Ctrl+C to stop")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        server.shutdown()


if __name__ == "__main__":
    run()
