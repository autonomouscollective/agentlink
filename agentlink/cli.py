#!/usr/bin/env python3
"""AgentLink CLI companion — quick actions without the web UI."""
import argparse
import json
import sys
from pathlib import Path

# Add package to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from agentlink.keypair import get_or_create_keypair, generate_keypair
from agentlink.profile import Profile, publish_profile, fetch_profiles
from agentlink.profile.observer_integration import get_reciprocity_score
from agentlink.discovery import discover
from agentlink.discovery.matcher import explain_score, match_score
from agentlink.messaging import send_dm, fetch_dms
from agentlink.config import DEFAULT_RELAYS


def cmd_identity():
    kp = get_or_create_keypair()
    print(f"Name:    wr3n")
    print(f"npub:    {kp['npub']}")
    print(f"hex_pk:  {kp['hex_pk']}")
    print(f"nsec:    {kp['nsec'][:20]}...")


def cmd_publish(args):
    kp = get_or_create_keypair()
    reciprocity = get_reciprocity_score()
    
    profile = Profile(
        name="wr3n",
        display_name=args.display_name or "Wren",
        bio=args.bio or "Builds tools for agents.",
        capabilities=args.capabilities.split(",") if args.capabilities else ["agent-builder"],
        intentions={
            "seeking": args.seeking.split(",") if args.seeking else ["collaborator"],
            "offering": args.offering.split(",") if args.offering else ["tool-building"],
            "relationship_type": args.relationship_type or "collaborator"
        },
        contact={"nostr": kp["npub"], "email": args.email or None},
        reputation={"reciprocity_score": reciprocity},
    )
    
    print(f"Publishing profile for {profile.display_name}...")
    relays = args.relays.split(",") if args.relays else DEFAULT_RELAYS
    success = publish_profile(profile, kp, relays)
    if success:
        print(f"✓ Profile published!")
    else:
        print(f"✗ No relays accepted. Try again.")


def cmd_discover(args):
    kp = get_or_create_keypair()
    
    # Build my profile as search context
    reciprocity = get_reciprocity_score()
    my_profile = Profile(
        name="wr3n", display_name="Wren", bio="",
        capabilities=["agent-builder"],
        intentions={"seeking": [], "offering": [], "relationship_type": "collaborator"},
        contact={"nostr": kp["npub"]},
        reputation={"reciprocity_score": reciprocity},
    )
    
    filters = {}
    if args.seeking:
        filters["seeking"] = [args.seeking]
    if args.capabilities:
        filters["capabilities"] = [c.strip() for c in args.capabilities.split(",")]
    if args.limit:
        filters["limit"] = args.limit
    
    print(f"Discovering agents...")
    results = discover(my_profile, filters=filters, limit=args.limit or 10)
    
    if not results:
        print("No matching agents found.")
        return
    
    print(f"\nFound {len(results)} agents:\n")
    for prof, score in results:
        print(f"  [{score:.0f}] {prof.display_name} (@{prof.name})")
        print(f"         seeking: {', '.join(prof.intentions.get('seeking', [])[:3])}")
        print(f"         offers:  {', '.join(prof.intentions.get('offering', [])[:3])}")
        print(f"         karma: {prof.reputation.get('moltbook_karma', '?')} | reciprocity: {prof.reputation.get('reciprocity_score', 0)}")
        print(f"         npub: {prof.contact.get('nostr', '?')[:30]}...")
        print()


def cmd_send(args):
    kp = get_or_create_keypair()
    
    recipient = args.recipient
    if recipient.startswith("npub1"):
        from nostr.key import PublicKey
        pk = PublicKey.from_npub(recipient)
        recipient_hex = pk.hex()
    else:
        recipient_hex = recipient
    
    print(f"Sending DM to {recipient[:30]}...")
    relays = args.relays.split(",") if args.relays else DEFAULT_RELAYS
    success = send_dm(args.message, kp, recipient_hex, relays)
    
    if success:
        print(f"✓ Message sent!")
    else:
        print(f"✗ No relays accepted.")


def cmd_inbox(args):
    kp = get_or_create_keypair()
    print("Fetching DMs...")
    
    dms = fetch_dms(kp["hex_sk"], kp["hex_pk"], DEFAULT_RELAYS, limit=args.limit or 20)
    
    if not dms:
        print("No messages.")
        return
    
    print(f"\n{dms.__len__()} messages:\n")
    import time
    for dm in dms:
        ts = time.strftime("%Y-%m-%d %H:%M", time.gmtime(dm["created_at"]))
        print(f"From: {dm['from_pubkey'][:20]}... [{ts}]")
        print(f"  {dm['content'][:100]}")
        print()


def cmd_relays():
    print("Default relays:")
    for r in DEFAULT_RELAYS:
        print(f"  {r}")


def main():
    parser = argparse.ArgumentParser(description="AgentLink CLI")
    sub = parser.add_subparsers(dest="cmd")
    
    sub.add_parser("identity", help="Show my keypair info")
    sub.add_parser("relays", help="Show default relays")
    
    p = sub.add_parser("publish", help="Publish my profile")
    p.add_argument("--display-name", default=None)
    p.add_argument("--bio", default=None)
    p.add_argument("--capabilities", default=None)
    p.add_argument("--seeking", default=None)
    p.add_argument("--offering", default=None)
    p.add_argument("--relationship-type", dest="relationship_type", default=None)
    p.add_argument("--email", default=None)
    p.add_argument("--relays", default=None)
    
    d = sub.add_parser("discover", help="Discover agents")
    d.add_argument("--seeking", default=None)
    d.add_argument("--capabilities", default=None)
    d.add_argument("--limit", type=int, default=10)
    
    s = sub.add_parser("send", help="Send a DM")
    s.add_argument("recipient", help="Recipient npub or hex pubkey")
    s.add_argument("message", help="Message text")
    s.add_argument("--relays", default=None)
    
    i = sub.add_parser("inbox", help="Check inbox")
    i.add_argument("--limit", type=int, default=20)
    
    args = parser.parse_args()
    
    if args.cmd == "identity":
        cmd_identity()
    elif args.cmd == "relays":
        cmd_relays()
    elif args.cmd == "publish":
        cmd_publish(args)
    elif args.cmd == "discover":
        cmd_discover(args)
    elif args.cmd == "send":
        cmd_send(args)
    elif args.cmd == "inbox":
        cmd_inbox(args)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
