"""
Assign reviews to canonical aspect buckets (multi-label).

Layer 1: MouthShut structured aspect scores when present (except premium — tracked separately).
Layer 2: Keyword scan on review text (all sources), with explainable guards.
"""

from __future__ import annotations

from dataclasses import dataclass

from app.constants.canonical_aspects import (
    MOUTHSHUT_FIELD_MAP,
    MOUTHSHUT_PREMIUM_FIELD,
    CanonicalAspect,
)
from app.services.aspect_tagging_guards import guarded_keyword_tags


@dataclass(frozen=True)
class OrganizedReview:
    company_name: str
    source: str
    aspects: tuple[CanonicalAspect, ...]
    has_structured_premium: bool
    title: str
    content: str


def _has_mouthshut_score(value: object) -> bool:
    if value is None:
        return False
    text = str(value).strip()
    return text.isdigit() and 1 <= int(text) <= 5


def has_structured_premium(row: dict) -> bool:
    return _has_mouthshut_score(row.get(MOUTHSHUT_PREMIUM_FIELD))


def tag_from_mouthshut_fields(row: dict) -> set[CanonicalAspect]:
    """Structured MouthShut reviewer aspect scores (premium excluded)."""
    tags: set[CanonicalAspect] = set()
    for field, aspect in MOUTHSHUT_FIELD_MAP.items():
        if _has_mouthshut_score(row.get(field)):
            tags.add(aspect)
    return tags


def tag_from_keywords(text: str, company_name: str = "") -> set[CanonicalAspect]:
    """Keyword-based multi-label tagging on review text."""
    return set(guarded_keyword_tags(text, company_name).keys())


def mouthshut_field_reasons(row: dict) -> dict[str, list[str]]:
    """Structured MouthShut reasons keyed by aspect value or pricing_structured."""
    reasons: dict[str, list[str]] = {}
    for field, aspect in MOUTHSHUT_FIELD_MAP.items():
        value = row.get(field)
        if _has_mouthshut_score(value):
            reasons.setdefault(aspect.value, []).append(f"mouthshut:{field}={value}")
    premium_value = row.get(MOUTHSHUT_PREMIUM_FIELD)
    if _has_mouthshut_score(premium_value):
        reasons.setdefault("pricing_structured", []).append(
            f"mouthshut:{MOUTHSHUT_PREMIUM_FIELD}={premium_value}"
        )
    return reasons


def keyword_match_reasons(text: str, company_name: str = "") -> dict[CanonicalAspect, list[str]]:
    """Map each aspect to the keywords that matched in text."""
    return guarded_keyword_tags(text, company_name)


def aspect_match_reasons(row: dict, *, source: str) -> dict[str, list[str]]:
    """Explain why each aspect was assigned (structured field and/or keywords)."""
    title = (row.get("title") or "").strip()
    content = (row.get("content") or row.get("cleaned_content") or "").strip()
    text = f"{title} {content}".strip()
    company_name = (row.get("company_name") or "").strip()

    reasons: dict[str, list[str]] = {}
    if source == "mouthshut":
        for key, field_reasons in mouthshut_field_reasons(row).items():
            reasons.setdefault(key, []).extend(field_reasons)

    for aspect, keyword_reasons in keyword_match_reasons(text, company_name).items():
        reasons.setdefault(aspect.value, []).extend(keyword_reasons)

    return reasons


def organize_review(row: dict, *, source: str) -> OrganizedReview:
    """
    Return canonical aspect tags for one review.

    MouthShut rows use structured fields plus keyword scan.
    Play Store and PolicyBazaar use keyword scan only.
    MouthShut premium scores are tracked separately from text-based Price/Value.
    """
    title = (row.get("title") or "").strip()
    content = (row.get("content") or row.get("cleaned_content") or "").strip()
    text = f"{title} {content}".strip()
    company_name = (row.get("company_name") or "").strip()

    tags: set[CanonicalAspect] = set()
    structured_premium = source == "mouthshut" and has_structured_premium(row)

    if source == "mouthshut":
        tags |= tag_from_mouthshut_fields(row)
    tags |= tag_from_keywords(text, company_name)

    return OrganizedReview(
        company_name=company_name,
        source=source,
        aspects=tuple(sorted(tags, key=lambda aspect: aspect.value)),
        has_structured_premium=structured_premium,
        title=title,
        content=content,
    )
