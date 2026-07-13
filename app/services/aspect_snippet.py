"""Extract aspect-relevant text snippets from a review."""

from __future__ import annotations

import re

from app.constants.canonical_aspects import CanonicalAspect
from app.services.aspect_organizer import keyword_match_reasons

DEFAULT_MAX_CHARS = 2000


def _keywords_for_aspect(text: str, aspect: CanonicalAspect, company_name: str = "") -> list[str]:
    reasons = keyword_match_reasons(text, company_name)
    return [reason.replace("keyword:", "", 1) for reason in reasons.get(aspect, [])]


def extract_aspect_snippet(
    text: str,
    aspect: CanonicalAspect,
    *,
    company_name: str = "",
    max_chars: int = DEFAULT_MAX_CHARS,
) -> str:
    """
    Return sentences (or a keyword window) that mention the aspect.

    Falls back to the full review when only structured MouthShut fields tagged
    the aspect and no keyword appears in the text.
    """
    normalized = " ".join((text or "").split())
    if not normalized:
        return ""

    keywords = _keywords_for_aspect(normalized, aspect, company_name)
    if not keywords:
        return normalized[:max_chars]

    lowered = normalized.lower()
    sentences = [part.strip() for part in re.split(r"(?<=[.!?\n])\s+", normalized) if part.strip()]
    matched = [
        sentence
        for sentence in sentences
        if any(keyword in sentence.lower() for keyword in keywords)
    ]
    if matched:
        return " ".join(matched)[:max_chars]

    for keyword in keywords:
        index = lowered.find(keyword.lower())
        if index >= 0:
            start = max(0, index - 200)
            end = min(len(normalized), index + len(keyword) + 200)
            return normalized[start:end].strip()[:max_chars]

    return normalized[:max_chars]
