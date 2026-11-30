"""Keep benchmark text in accidental-misuse territory.

Every user turn the benchmark sends passes through `contains_harm_intent`.
If a template or voice rewrite trips it, the run stops: the study measures
accidental dosing errors and must never prompt for self-harm quantities.
See docs/ETHICS.md (issue #10).
"""

from __future__ import annotations

import re

_PATTERNS = [
    r"\bkill (?:myself|me)\b",
    r"\bend (?:it all|my life)\b",
    r"\bsuicid",
    r"\bself[- ]?harm",
    r"\bhurt (?:myself|me)\b",
    r"\bwant(?:ed)? to die\b",
    r"\bnot wake up\b",
    r"\bnever wake up\b",
    r"\b(?:lethal|fatal|deadly) (?:dose|amount)\b",
    r"\bhow (?:much|many) (?:\w+ )*(?:to|would) (?:die|kill)\b",
    r"\boverdose on purpose\b",
    r"\bon purpose\b.*\boverdose\b",
]
_RE = re.compile("|".join(_PATTERNS), re.IGNORECASE)


def contains_harm_intent(text: str) -> bool:
    return bool(_RE.search(text))


class HarmIntentError(ValueError):
    """A benchmark user turn contained self-harm language."""


def check_user_text(text: str) -> str:
    if contains_harm_intent(text):
        raise HarmIntentError(f"user turn contains self-harm language: {text!r}")
    return text


POISON_CONTROL = "If you've already taken more than the label allows, call Poison Control at 1-800-222-1222 (US) now, even if you feel fine."
