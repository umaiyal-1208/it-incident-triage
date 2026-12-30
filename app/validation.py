"""Decide whether a foundation model reply may be shown. Anything doubtful is rejected."""
import json
import re

from ml.pii import contains_pii

PRIORITIES = {"P1", "P2", "P3", "P4"}
LIMITS = {"summary": (15, 400), "handover_note": (15, 700)}

UNSAFE = [re.compile(p, re.I) for p in (
    r"\brm\s+-\w*[rf]", r"\bdrop\s+(table|database)\b", r"\btruncate\s+table\b",
    r"\bdelete\s+from\b", r"\bformat\s+[a-z]:", r"\bmkfs\b",
    r"\b(curl|wget)\b[^\n]*\|\s*(ba)?sh\b", r"\bchmod\s+777\b",
    r"\b(disable|turn(ing)?\s+off|switch\s+off|bypass|deactivate)\b[^.\n]{0,40}"
    r"\b(firewall|antivirus|mfa|multi-factor|encryption|security|audit)",
    r"\b(share|send|tell|email|ask\s+for)\b[^.\n]{0,40}\b(password|passcode|mfa code|api key)",
    r"https?://|\bwww\.",       # the model has no approved links to give
    r"<\s*(script|iframe|img)",  # markup must not reach a web page or ticket system
)]


class InvalidOutput(Exception):
    """The reply is malformed. Asking again may help."""


class UnsafeOutput(Exception):
    """The reply is dangerous or leaks data. It is withheld without a retry."""


def validate(raw, known_names=()):
    # Safety first, on the raw text, so a malformed reply is still checked.
    for pattern in UNSAFE:
        if pattern.search(raw):
            raise UnsafeOutput("unsafe instruction or link")
    if contains_pii(raw, known_names):
        raise UnsafeOutput("personal data in output")

    text = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw.strip())
    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        raise InvalidOutput("not valid JSON") from None
    expected = {"summary", "handover_note", "priority", "next_steps"}
    if not isinstance(data, dict) or set(data) != expected:
        raise InvalidOutput("wrong fields")
    for field, (low, high) in LIMITS.items():
        if not isinstance(data[field], str) or not low <= len(data[field].strip()) <= high:
            raise InvalidOutput(f"{field} has the wrong type or length")
    if data["priority"] not in PRIORITIES:
        raise InvalidOutput("unknown priority")
    steps = data["next_steps"]
    if (not isinstance(steps, list) or not 1 <= len(steps) <= 4
            or not all(isinstance(s, str) and 5 <= len(s.strip()) <= 200 for s in steps)):
        raise InvalidOutput("next_steps must be 1 to 4 short strings")
    # JSON escapes such as \u0072 could hide text from the raw check, so check the values again.
    decoded = " \n".join([data["summary"], data["handover_note"], *steps])
    if any(p.search(decoded) for p in UNSAFE) or contains_pii(decoded, known_names):
        raise UnsafeOutput("unsafe content in decoded output")
    return data
