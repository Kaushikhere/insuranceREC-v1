"""
Rules-based review refinement for Play Store insurance data.

Cleans text, removes noise, classifies aspects, and assigns quality tiers
so NLP runs on insurance signal instead of vague one-liners.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from enum import Enum


class ReviewAspect(str, Enum):
    CLAIMS = "claims"
    CUSTOMER_SERVICE = "customer_service"
    POLICY_COVERAGE = "policy_coverage"
    HOSPITAL_NETWORK = "hospital_network"
    APP_PERFORMANCE = "app_performance"
    GENERAL_INSURANCE = "general_insurance"
    VAGUE = "vague"
    MIXED = "mixed"


class QualityTier(str, Enum):
    HIGH = "high"      # Strong insurance signal, usable for trust/NLP
    MEDIUM = "medium"  # Some signal; usable with caution
    LOW = "low"        # Vague or pure app noise; exclude from core NLP


ASPECT_KEYWORDS: dict[ReviewAspect, tuple[str, ...]] = {
    ReviewAspect.CLAIMS: (
        "claim",
        "settlement",
        "cashless",
        "reimbursement",
        "approved",
        "rejected",
        "denied",
        "intimation",
    ),
    ReviewAspect.CUSTOMER_SERVICE: (
        "customer service",
        "customer care",
        "support",
        "helpline",
        "call center",
        "response",
        "staff",
        "agent",
        "advisor",
    ),
    ReviewAspect.POLICY_COVERAGE: (
        "policy",
        "coverage",
        "premium",
        "benefits",
        "exclusion",
        "renewal",
        "package",
        "plan",
    ),
    ReviewAspect.HOSPITAL_NETWORK: (
        "hospital",
        "network",
        "doctor",
        "surgery",
        "treatment",
        "medical",
        "cashless hospital",
    ),
    ReviewAspect.APP_PERFORMANCE: (
        "app",
        "crash",
        "hang",
        "login",
        "password",
        "otp",
        "interface",
        "ui",
        "bug",
        "slow",
        "website",
        "portal",
    ),
}

VAGUE_PHRASES = frozenset(
    {
        "good",
        "bad",
        "nice",
        "super",
        "best",
        "worst",
        "ok",
        "okay",
        "great",
        "poor",
        "excellent",
        "awesome",
        "pathetic",
        "not good",
        "very good",
        "very bad",
        "good app",
        "bad app",
        "nice app",
        "worst app",
        "good service",
        "bad service",
        "five star",
        "1 star",
    }
)


INSURANCE_HINT_TERMS = (
    "policy",
    "claim",
    "health",
    "insurance",
    "hospital",
    "coverage",
    "service",
    "premium",
    "cashless",
    "mediclaim",
    "renewal",
    "settlement",
    "support",
    "care",
    "treatment",
    "doctor",
    "benefit",
    "insurer",
)


def has_insurance_hint(content: str) -> bool:
    content_lower = content.lower()
    return any(term in content_lower for term in INSURANCE_HINT_TERMS)


@dataclass(frozen=True)
class RefinedReview:
    review_id: str
    company_name: str
    rating: int
    original_content: str
    cleaned_content: str
    word_count: int
    primary_aspect: ReviewAspect
    aspect_scores: dict[str, int]
    quality_tier: QualityTier
    nlp_ready: bool
    exclude_reason: str | None = None


def clean_content(text: str) -> str:
    """Normalize whitespace and strip noise characters."""
    if not text:
        return ""
    cleaned = text.strip()
    cleaned = re.sub(r"\s+", " ", cleaned)
    return cleaned


def is_vague_review(content: str) -> bool:
    """True when review is too short or only generic praise/complaint."""
    normalized = content.lower().strip(" .!?,")
    if normalized in VAGUE_PHRASES:
        return True
    words = normalized.split()
    if len(words) <= 2 and len(normalized) < 20:
        return True
    return False


def score_aspects(content: str) -> dict[ReviewAspect, int]:
    """Count keyword hits per insurance aspect."""
    content_lower = content.lower()
    scores: dict[ReviewAspect, int] = {}
    for aspect, keywords in ASPECT_KEYWORDS.items():
        scores[aspect] = sum(1 for keyword in keywords if keyword in content_lower)
    return scores


def pick_primary_aspect(scores: dict[ReviewAspect, int]) -> ReviewAspect:
    """Choose the dominant aspect; mark mixed when insurance and app tie."""
    priority = (
        ReviewAspect.CLAIMS,
        ReviewAspect.HOSPITAL_NETWORK,
        ReviewAspect.CUSTOMER_SERVICE,
        ReviewAspect.POLICY_COVERAGE,
        ReviewAspect.APP_PERFORMANCE,
    )
    max_score = max(scores.values())
    if max_score == 0:
        return ReviewAspect.VAGUE

    candidates = [aspect for aspect, score in scores.items() if score == max_score]
    if len(candidates) == 1:
        return candidates[0]

    insurance_aspects = {
        ReviewAspect.CLAIMS,
        ReviewAspect.HOSPITAL_NETWORK,
        ReviewAspect.CUSTOMER_SERVICE,
        ReviewAspect.POLICY_COVERAGE,
    }
    has_insurance = any(aspect in insurance_aspects for aspect in candidates)
    has_app = ReviewAspect.APP_PERFORMANCE in candidates
    if has_insurance and has_app:
        return ReviewAspect.MIXED

    for aspect in priority:
        if aspect in candidates:
            return aspect
    return ReviewAspect.MIXED


def assign_quality_tier(
    content: str,
    scores: dict[ReviewAspect, int],
    primary_aspect: ReviewAspect,
    rating: int,
) -> tuple[QualityTier, bool, str | None]:
    """Return quality tier, nlp_ready flag, and optional exclude reason."""
    if is_vague_review(content):
        return QualityTier.LOW, False, "vague_or_too_short"

    insurance_score = (
        scores[ReviewAspect.CLAIMS]
        + scores[ReviewAspect.CUSTOMER_SERVICE]
        + scores[ReviewAspect.POLICY_COVERAGE]
        + scores[ReviewAspect.HOSPITAL_NETWORK]
    )
    app_score = scores[ReviewAspect.APP_PERFORMANCE]
    word_count = len(content.split())

    if insurance_score >= 2 or (insurance_score >= 1 and word_count >= 8):
        return QualityTier.HIGH, True, None

    if insurance_score >= 1:
        return QualityTier.MEDIUM, True, None

    # Keep substantive positive reviews so NLP data is not only complaints.
    if rating >= 4 and (has_insurance_hint(content) or word_count >= 8):
        tier = QualityTier.HIGH if word_count >= 12 else QualityTier.MEDIUM
        return tier, True, None

    if app_score >= 1 and word_count >= 6:
        return QualityTier.MEDIUM, False, None

    if primary_aspect == ReviewAspect.VAGUE and word_count < 5:
        return QualityTier.LOW, False, "no_clear_aspect"

    if word_count >= 10:
        return QualityTier.MEDIUM, False, None

    return QualityTier.LOW, False, "insufficient_signal"


def refine_review(
    *,
    review_id: str,
    company_name: str,
    rating: int,
    content: str,
) -> RefinedReview:
    """Run full refinement pipeline on one review."""
    cleaned = clean_content(content)
    scores = score_aspects(cleaned)
    primary = pick_primary_aspect(scores)
    quality, nlp_ready, exclude_reason = assign_quality_tier(
        cleaned, scores, primary, rating
    )

    return RefinedReview(
        review_id=review_id,
        company_name=company_name,
        rating=rating,
        original_content=content,
        cleaned_content=cleaned,
        word_count=len(cleaned.split()) if cleaned else 0,
        primary_aspect=primary,
        aspect_scores={aspect.value: score for aspect, score in scores.items()},
        quality_tier=quality,
        nlp_ready=nlp_ready,
        exclude_reason=exclude_reason,
    )
