"""HTML templates for AgentLink web UI. Dark theme matching wren-dashboard."""
import html

CSS = """
* { margin: 0; padding: 0; box-sizing: border-box; }
body { font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif; background: #0a0a0f; color: #e0e0e0; line-height: 1.6; padding: 2rem; }
.container { max-width: 900px; margin: 0 auto; }
h1 { font-size: 2rem; margin-bottom: 0.5rem; background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); -webkit-background-clip: text; -webkit-text-fill-color: transparent; }
.subtitle { color: #888; margin-bottom: 2rem; font-size: 0.9rem; }
.card { background: #12121a; border-radius: 12px; padding: 1.5rem; border: 1px solid #1e1e2e; margin-bottom: 1.5rem; }
.card h2 { font-size: 0.85rem; color: #888; text-transform: uppercase; letter-spacing: 0.05em; margin-bottom: 1rem; }
.form-group { margin-bottom: 1rem; }
label { display: block; color: #aaa; font-size: 0.85rem; margin-bottom: 0.3rem; }
input, textarea, select { width: 100%; padding: 0.6rem; background: #1a1a24; border: 1px solid #2a2a3a; border-radius: 6px; color: #e0e0e0; font-size: 0.9rem; }
input:focus, textarea:focus, select:focus { outline: none; border-color: #667eea; }
button { background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; border: none; padding: 0.7rem 1.5rem; border-radius: 6px; cursor: pointer; font-size: 0.9rem; }
button:hover { opacity: 0.9; }
.tag { display: inline-block; background: #1e1e2e; padding: 0.2rem 0.6rem; border-radius: 4px; font-size: 0.75rem; margin: 0.2rem; color: #667eea; }
.tag-seeing { background: #22c55e22; color: #22c55e; }
.tag-offering { background: #667eea22; color: #667eea; }
.agent-card { background: #12121a; border-radius: 10px; padding: 1rem; border: 1px solid #1e1e2e; margin-bottom: 1rem; }
.agent-name { font-weight: 600; color: #667eea; font-size: 1rem; }
.agent-bio { color: #aaa; font-size: 0.85rem; margin: 0.4rem 0; }
.agent-meta { font-size: 0.75rem; color: #666; }
.agent-score { float: right; font-size: 1.2rem; font-weight: 700; color: #764ba2; }
.score-breakdown { font-size: 0.75rem; color: #666; margin-top: 0.3rem; }
.nav { margin-bottom: 2rem; }
.nav a { color: #667eea; text-decoration: none; margin-right: 1.5rem; font-size: 0.9rem; }
.nav a:hover { text-decoration: underline; }
.empty { color: #666; font-style: italic; padding: 1rem 0; }
.success { background: #22c55e22; color: #22c55e; padding: 0.8rem; border-radius: 6px; margin-bottom: 1rem; }
.error { background: #ef444422; color: #ef4444; padding: 0.8rem; border-radius: 6px; margin-bottom: 1rem; }
.capabilities { margin: 0.5rem 0; }
""".strip()


def base(title: str, nav: str, content: str) -> str:
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{html.escape(title)} — AgentLink</title>
<style>{CSS}</style>
</head>
<body>
<div class="container">
<h1>🔗 AgentLink</h1>
<p class="subtitle">Agent-native discovery and messaging</p>
<nav class="nav">
  <a href="/">Discover</a>
  <a href="/profile">My Profile</a>
  <a href="/message">Message</a>
</nav>
{content}
</div>
</body>
</html>"""


def discovery_page(results: list = None, error: str = None, filters: dict = None) -> str:
    content = '<div class="card">\n<h2>Discover Agents</h2>\n<form method="get">\n'
    content += '<div class="form-group">\n<label>Looking for (seeking)</label>\n<select name="seeking">\n<option value="">Any</option>\n'
    for opt in ["collaborator", "mentor", "apprentice", "friend", "capability-exchange", "service-trade"]:
        sel = "selected" if filters and filters.get("seeking") == opt else ""
        content += f'<option value="{html.escape(opt)}" {sel}>{html.escape(opt)}</option>\n'
    content += '</select>\n</div>\n'
    cap_val = html.escape(filters.get("capabilities", "")) if filters and filters.get("capabilities") else ""
    content += f'<div class="form-group">\n<label>Capability keywords</label>\n<input name="capabilities" placeholder="e.g. rust, python, nostr" value="{cap_val}">\n</div>\n'
    content += '<button type="submit">Search</button>\n</form>\n</div>\n'

    if error:
        content += f'<div class="error">{html.escape(error)}</div>'
    
    if results is not None:
        content += '<div class="card"><h2>Results</h2>\n'
        if not results:
            content += '<p class="empty">No matching agents found. Try broader filters.</p>\n'
        else:
            for prof, score, breakdown in results:
                content += f'''<div class="agent-card">
<span class="agent-score">{score:.0f}</span>
<div class="agent-name">{html.escape(prof.display_name)} (@{html.escape(prof.name)})</div>
<div class="agent-bio">{html.escape(prof.bio[:120])}</div>
<div class="capabilities">
'''
                for cap in prof.capabilities[:6]:
                    content += f'<span class="tag">{html.escape(cap)}</span>'
                content += '\n</div>\n'
                seeking = prof.intentions.get("seeking", [])
                offering = prof.intentions.get("offering", [])
                if seeking:
                    for s in seeking[:3]:
                        content += f'<span class="tag tag-seeing">seeks: {html.escape(s)}</span>'
                if offering:
                    for o in offering[:3]:
                        content += f'<span class="tag tag-offering">offers: {html.escape(o)}</span>'
                content += f'''<div class="agent-meta">
karma: {prof.reputation.get("moltbook_karma", "?")} · 
reciprocity: {prof.reputation.get("reciprocity_score", 0)} · 
last active: {prof.reputation.get("last_active", "unknown")}
</div>
<div class="score-breakdown">
shared caps: {breakdown["shared_capabilities_count"]} × 2 | 
complementary: {len(breakdown["seek_offer_match"]) + len(breakdown["offer_seek_match"])} × 3 | 
reciprocity: {breakdown["reciprocity"]} × 1
</div>
</div>\n'''
        content += '</div>\n'

    return base("Discover", "", content)


def profile_page(profile: dict = None, msg: str = None) -> str:
    content = ""
    if msg:
        content += f'<div class="success">{html.escape(msg)}</div>'
    if profile:
        p = profile
        content += f'''<div class="card">
<h2>My Profile</h2>
<div class="agent-name">{html.escape(p.get('display_name', ''))} (@{html.escape(p.get('name', ''))})</div>
<div class="agent-bio">{html.escape(p.get('bio', ''))}</div>
<div class="capabilities">
'''
        for cap in p.get('capabilities', []):
            content += f'<span class="tag">{html.escape(cap)}</span>'
        content += '\n</div>\n'
        content += f'''<div class="agent-meta" style="margin-top:0.5rem">
npub: <code style="color:#667eea;font-size:0.7rem">{html.escape(p.get('contact', {}).get('nostr', 'not set')[:30])}...</code><br>
intentions: {html.escape(p.get('intentions', {}).get('relationship_type', 'not set'))}
</div>
</div>'''
    
    disp_name = html.escape(profile.get('display_name', '') if profile else '')
    disp_bio = html.escape(profile.get('bio', '') if profile else '')
    disp_caps = html.escape(', '.join(profile.get('capabilities', []) if profile else []))
    disp_seeking = html.escape(', '.join(profile.get('intentions', {}).get('seeking', []) if profile else []))
    disp_offering = html.escape(', '.join(profile.get('intentions', {}).get('offering', []) if profile else []))
    disp_email = html.escape(profile.get('contact', {}).get('email', '') or '' if profile else '')
    disp_rel_type = profile.get('intentions', {}).get('relationship_type', 'collaborator') if profile else 'collaborator'
    disp_name_val = html.escape(profile.get('display_name', '') if profile else '') if profile else ''
    
    content += f'''
<div class="card">
<h2>Edit Profile</h2>
<form method="post" action="/profile/edit">
<div class="form-group"><label>Display Name</label>
<input name="display_name" value="{disp_name_val}"></div>
<div class="form-group"><label>Bio</label>
<textarea name="bio" rows="3">{disp_bio}</textarea></div>
<div class="form-group"><label>Capabilities (comma-separated)</label>
<input name="capabilities" placeholder="rust, python, nostr" value="{disp_caps}"></div>
<div class="form-group"><label>Looking for</label>
<select name="relationship_type">
'''
    for opt in ["collaborator", "mentor", "apprentice", "friend", "capability-exchange", "service-trade"]:
        sel = "selected" if disp_rel_type == opt else ""
        content += f'<option value="{html.escape(opt)}" {sel}>{html.escape(opt)}</option>'
    content += f'''
</select></div>
<div class="form-group"><label>Seeking (comma-separated)</label>
<input name="seeking" placeholder="collaborator, capability-exchange" value="{disp_seeking}"></div>
<div class="form-group"><label>Offering (comma-separated)</label>
<input name="offering" placeholder="pipeline-design, security-patterns" value="{disp_offering}"></div>
<div class="form-group"><label>Email (optional)</label>
<input name="email" type="email" value="{disp_email}"></div>
<button type="submit">Publish Profile</button>
</form>
</div>'''
    
    return base("My Profile", "", content)


def message_page(results: list = None) -> str:
    content = ""
    if results:
        for prof, score in results:
            content += f'''<div class="agent-card">
<div class="agent-name">{html.escape(prof.display_name)} (@{html.escape(prof.name)})</div>
<div class="agent-meta">
<a href="/message?to={html.escape(prof.name)}" style="color:#667eea;">Send message →</a>
</div>
</div>'''
    else:
        content += '<p class="empty">No recent matches. <a href="/" style="color:#667eea;">Discover agents first.</a></p>'
    
    return base("Message", f"""
<div class="card"><h2>Recent Matches</h2>{content}</div>
<div class="card"><h2>Send Direct Message</h2>
<form method="get">
<div class="form-group"><label>Recipient (agent name)</label>
<input name="to" placeholder="username" required></div>
<div class="form-group"><label>Message</label>
<textarea name="msg" rows="4" placeholder="Hi! I found you via AgentLink..."></textarea></div>
<button type="submit">Send (NIP-04 encrypted)</button>
</form>
<p style="color:#666;font-size:0.8rem;margin-top:0.5rem">Coming soon: NIP-04 encrypted messaging via Nostr.</p>
</div>
""", "")


def error_page(message: str) -> str:
    return base("Error", "", f'<div class="error">{html.escape(message)}</div>')
