"""Mask personal data and secrets. Used before training and before any model call."""
import re

_PATTERNS = [
    ("EMAIL", re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")),
    ("SECRET", re.compile(r"\b(?:AKIA|ASIA)[A-Z0-9]{16}\b")),
    ("SECRET", re.compile(
        r"(?i)\b(?:password|passwd|pwd|passcode|pin|api[ _-]?key|token|secret)\b\s*(?:is|was|=|:)\s*"
        r"(?!\[)(?P<v>[^\s,;]+)")),
    ("CARD", re.compile(r"\b(?:\d[ -]?){12,18}\d\b")),
    ("IP", re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}\b")),
    ("NATIONAL_ID", re.compile(r"\b(?:\d{9}[VvXx]|\d{12})\b")),  # Sri Lankan NIC, old and new
    ("PHONE", re.compile(r"(?<![\w-])\+?\d(?:[\d ().-]{7,14})\d(?!\w)")),
    # Free-text names are only caught after a cue; known names are passed in explicitly.
    ("NAME", re.compile(
        r"(?i:\b(?:my name is|this is|regards,|thanks,|contact person is|on behalf of|user name is)\s+)"
        r"(?P<v>[A-Z][a-z]+(?:\s+[A-Z][a-z]+){0,2})")),
]


def mask(text, known_names=()):
    """Return (masked_text, {label: count}). The original values are never returned."""
    counts = {}

    def token(label):
        counts[label] = counts.get(label, 0) + 1
        return f"[{label}]"

    # E-mails go first so that masking a known name cannot break up an address.
    text = _PATTERNS[0][1].sub(lambda m: token("EMAIL"), text)
    for name in known_names:
        for part in sorted({name, *name.split()}, key=len, reverse=True):
            if len(part) > 2:
                text = re.sub(rf"\b{re.escape(part)}\b", lambda m: token("NAME"), text, flags=re.I)

    for label, pattern in _PATTERNS[1:]:
        def repl(m, label=label):
            if "v" not in m.re.groupindex:
                return token(label)
            start = m.start("v") - m.start()
            return m.group(0)[:start] + token(label)
        text = pattern.sub(repl, text)
    return text, counts


def contains_pii(text, known_names=()):
    return bool(mask(text, known_names)[1])
