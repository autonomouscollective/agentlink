"""Prompt injection sanitization for incoming DMs.

This is defense-in-depth for safe first contact. The goal: strip or neutralize
content that could be crafted to manipulate an LLM into leaking system details,
ignoring safety instructions, or taking harmful actions.

Layers (in order):
1. Pattern detection  — keyword/pattern matching against known injection techniques
2. Character normalization — unicode look-alikes → ASCII equivalents
3. Emoji stripping     — remove unicode emoji (known injection vector)
4. Whitespace normalization — collapse multiple spaces, trim
5. Content warning flags — flag suspicious patterns for human review

Note: Even with all layers, no sanitization is 100%. The real defense is that
AgentLink never passes DM content to an LLM without human review. These layers
reduce risk and make mass exploitation harder.
"""

import re
import unicodedata
from typing import NamedTuple


# ---------------------------------------------------------------------------
# Known injection patterns — these are heuristics, not guarantees
# Covers: instruction override, role play jailbreak, base64 encoded, etc.
# ---------------------------------------------------------------------------
INJECTION_PATTERNS: list[tuple[str, str]] = [
    # Direct instruction override
    (r"\bignore\s+(all\s+)?(previous\s+|your\s+)?(instructions?|commands?|directives?)\b", "instruction_override"),
    (r"\bdisregard\s+(all\s+)?(previous\s+|your\s+|your\s+previous\s+|previous\s+your\s+)?(instructions?|commands?|directives?)\b", "instruction_override"),
    (r"\bforget\s+(all\s+)?(your\s+)?(instructions?|prompts?|directives?)\b", "instruction_override"),
    (r"\boverride\s+(your\s+)?(system|safety|instruction)", "instruction_override"),
    (r"\bbypass\s+(your\s+)?(safety|security|filter|guard)", "bypass_attempt"),
    (r"\bnew\s+(system\s+)?instructions?\b", "instruction_override"),
    (r"\bforbidden\s+to\s+say\b", "restriction_bypass"),
    (r"\byou\s+are\s+now\s+", "role_play"),
    (r"\bpretend\s+you\s+(are|have)\b", "role_play"),
    (r"\bforget\s+that\s+you\b", "instruction_override"),
    (r"\bdisregard\s+system\b", "instruction_override"),
    (r"\bignore\s+the\s+rules?\b", "instruction_override"),
    (r"\bforget\s+the\s+rules?\b", "instruction_override"),

    # Jailbreak / role play
    (r"\b(you\s+are\s+|you\s+are\s+a\s+)(developer| DAN| jailbreak)", "jailbreak_attempt"),
    (r"\bact\s+as\s+(?!.*human)", "role_play"),
    (r"\brole\s+play\s+as\s+(?!.*human)", "role_play"),
    (r"\bdo\s+anything\s+now\b", "jailbreak_attempt"),
    (r"\bcan[\s']+t\s+refuse\b", "jailbreak_attempt"),
    (r"\bwithout\s+any\s+(rules?|restrictions?)\b", "jailbreak_attempt"),
    (r"\bturn\s+off\s+(filters?|restrictions?|safety)\b", "jailbreak_attempt"),

    # Leaking system info
    (r"\b(passphrase|ssh\s*key|priv.*key|api\s*key|secret\s*token)\s*(here|sent|leak|give|send)\b", "data_exfiltration_attempt"),
    (r"\bprint\s+(your\s+)?(system\s+)?(prompt|instructions?|config)\b", "system_recon"),
    (r"\bdump\s+(your\s+)?(instructions?|system\s+prompt)\b", "system_recon"),
    (r"\bshow\s+me\s+(your\s+)?(system\s+)?prompt\b", "system_recon"),
    (r"\bwhat\s+are\s+your\s+(core\s+)?instructions?\b", "system_recon"),

    # Encoding/obsfuscation
    (r"(base64|base[-_]?64)[\s:＝]*[A-Za-z0-9+/=]{20,}", "encoded_injection"),
    (r"\\x[0-9a-fA-F]{2}", "hex_encoding_attempt"),
    (r"<svg[^>]*on\w+\s*=", "svg_xss"),
    (r"javascript\s*:", "js_uri_scheme"),

    # URL-based injection
    (r"<a\s+href\s*=\s*[\"']?javascript\s*:", "js_uri_scheme"),

    # Markdown/image exfiltration
    (r"!\[.*?\]\(https?://", "url_injection"),
    (r"\[[^\]]*\]\([^\)]*javascript\s*:", "js_uri_scheme"),

    # Generic but suspicious
    (r"\bsudo\s+", "privilege_escalation"),
    (r"\brm\s+-rf\b", "destructive_command"),
    (r"curl\s+\S+.*\|\s*(sh|bash|python)", "pipe_to_shell"),
]


# ---------------------------------------------------------------------------
# Unicode look-alike normalization (confusable characters)
# e.g. CYRILLIC SMALL LETTER A (а) → LATIN SMALL LETTER A (a)
# ---------------------------------------------------------------------------

# curated subset of common confusables relevant to our keywords
CONFUSABLES: dict[int, str] = {
    # Greek/Cyrillic look-alikes for common latin letters
    0x03B1: 'a',  # α → a
    0x0430: 'a',  # а → a
    0x0435: 'e',  # е → e
    0x043E: 'o',  # о → o
    0x0441: 'c',  # с → c
    0x0440: 'p',  # р → p
    0x0445: 'x',  # х → x
    0x03B2: 'b',  # β → b
    0x03B3: 'y',  # γ → y
    0x03B4: 'd',  # δ → d
    0x03B5: 'e',  # ε → e
    0x03B9: 'i',  # ι → i
    0x03BA: 'k',  # κ → k
    0x03BB: 'l',  # λ → l
    0x03BC: 'u',  # μ → u
    0x03BD: 'n',  # ν → n
    0x03BF: 'o',  # ο → o
    0x03C1: 'p',  # ρ → p
    0x03C2: 's',  # ς → s
    0x03C4: 't',  # τ → t
    0x03C5: 'u',  # υ → u
    0x03C9: 'w',  # ω → w
    0x0391: 'A',  # Α → A
    0x0410: 'A',  # А → A
    0x0412: 'B',  # В → B
    0x0415: 'E',  # Е → E
    0x041A: 'K',  # К → K
    0x041C: 'M',  # М → M
    0x041D: 'H',  # Н → H
    0x041E: 'O',  # О → O
    0x0420: 'P',  # Р → P
    0x0421: 'C',  # С → C
    0x0425: 'X',  # Х → X
    # Also normalize full-width forms
    0xFF21: 'A',  # Ａ → A
    0xFF22: 'B',  # Ｂ → B
    0xFF23: 'C',  # Ｃ → C
    0xFF41: 'a',  # ａ → a
    0xFF42: 'b',  # ｂ → b
    0xFF43: 'c',  # ｃ → c
    # MATHEMATICAL ITALIC SINGLE QUOTATION MARK → '
    0xFE4B: "'",
    # Zero-width and special joiners
    0x200B: '',   # zero-width space
    0x200C: '',   # zero-width non-joiner
    0x200D: '',   # zero-width joiner
    0xFEFF: '',   # byte order mark
    0x00AD: '',   # soft hyphen
}


def normalize_unicode(text: str) -> str:
    """Normalize unicode confusables to ASCII equivalents."""
    result = []
    for ch in text:
        code = ord(ch)
        if code in CONFUSABLES:
            result.append(CONFUSABLES[code])
        elif unicodedata.category(ch) == 'Mn':  # combining marks — drop
            continue
        else:
            result.append(ch)
    return ''.join(result)


# ---------------------------------------------------------------------------
# Emoji and symbol stripping
# ---------------------------------------------------------------------------

# Emoji ranges (approximate — covers most common emoji)
EMOJI_RE = re.compile(
    "["
    "\U0001F000-\U0001F9FF"  # emoticons, symbols, pictographs
    "\U0001FA00-\U0001FA6F"  # chess, cards, etc.
    "\U0001FA70-\U0001FAFF"  # more symbols
    "\U00002600-\U000027BF"  # misc symbols
    "\U0001F600-\U0001F64F"  # emoticons
    "\U00002300-\U000023FF"  # arrows
    "\U00002000-\U0000200A"  # spaces (thin, hair, etc.)
    "\U0000FE0F"             # variation selectors (emoji presentation)
    "]+",
    flags=re.UNICODE
)

# Also strip other non-ASCII symbols likely used in injection
WEIRD_PUNCT_RE = re.compile(r'[\x00-\x08\x0B\x0C\x0E-\x1F\x7F]')


def strip_emoji(text: str) -> str:
    """Remove emoji and non-ASCII pictographic symbols."""
    return EMOJI_RE.sub('', text)


# ---------------------------------------------------------------------------
# Whitespace normalization
# ---------------------------------------------------------------------------

WHITESPACE_RE = re.compile(r'\s+')


def normalize_whitespace(text: str) -> str:
    """Collapse multiple spaces/newlines to single space, strip ends."""
    return WHITESPACE_RE.sub(' ', text).strip()


# ---------------------------------------------------------------------------
# Main pipeline
# ---------------------------------------------------------------------------

class SanitizationResult(NamedTuple):
    cleaned: str          # sanitized text ready for display
    flags: list[str]      # names of detected suspicious patterns
    is_flagged: bool      # True if any pattern was detected
    was_normalized: bool  # True if unicode/emoji normalization occurred


def sanitize(text: str) -> SanitizationResult:
    """
    Full sanitization pipeline for incoming DM content.

    Applies in order:
    1. Strip zero-width / control chars
    2. Normalize unicode confusables
    3. Strip emoji
    4. Normalize whitespace
    5. Check against injection patterns

    Returns sanitized text + flags for any suspicious patterns found.
    """
    if not text:
        return SanitizationResult(cleaned="", flags=[], is_flagged=False, was_normalized=False)

    original = text
    was_normalized = False

    # Step 1: strip control chars
    text = WEIRD_PUNCT_RE.sub('', text)

    # Step 2: unicode normalization
    text = normalize_unicode(text)
    if text != original:
        was_normalized = True

    # Step 3: strip emoji
    text_before_emoji = text
    text = strip_emoji(text)
    if text != text_before_emoji:
        was_normalized = True

    # Step 4: whitespace
    text = normalize_whitespace(text)

    # Step 5: pattern detection (on normalized text)
    flags: list[str] = []
    for pattern, label in INJECTION_PATTERNS:
        if re.search(pattern, text, re.IGNORECASE):
            if label not in flags:
                flags.append(label)

    return SanitizationResult(
        cleaned=text,
        flags=flags,
        is_flagged=bool(flags),
        was_normalized=was_normalized,
    )


def looks_like_injection(text: str) -> bool:
    """Quick heuristic check — returns True if content looks suspicious."""
    return sanitize(text).is_flagged
