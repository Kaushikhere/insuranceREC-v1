"""Human-facing explainability helpers for recommendation API responses."""

from __future__ import annotations

from collections import Counter

from app.schemas.recommendation import (
    PipelineStepView,
    PolicyRecommendationView,
    RecommendationConfidenceView,
)
from app.services.hybrid_recommender import FIT_TIE_BAND
from app.services.recommendation_presenter import format_cover_inr

EXCLUDED_STEP_LABELS: dict[str, str] = {
    "age_out_of_range": "age limits",
    "insufficient_cover": "cover amount",
    "over_budget": "budget",
    "premium_unknown_strict": "unknown premium (strict budget)",
    "specialized_product": "specialized product",
}


def _excluded_summary(excluded_reasons: list[str]) -> str:
    if not excluded_reasons:
        return "All policies passed eligibility checks"
    counts = Counter(excluded_reasons)
    parts = [
        f"{count} by {EXCLUDED_STEP_LABELS.get(reason, reason.replace('_', ' '))}"
        for reason, count in sorted(counts.items())
    ]
    return f"{len(excluded_reasons)} excluded ({'; '.join(parts)})"


def build_explainability_pipeline(
    *,
    age: int,
    cover_wanted: int,
    eligible_count: int,
    excluded_count: int,
    excluded_reasons: list[str],
    tie_break_applied: bool,
    top_n: int,
) -> list[PipelineStepView]:
    total = eligible_count + excluded_count
    return [
        PipelineStepView(
            key="profile",
            label="Your requirements",
            detail=f"Age {age}, {format_cover_inr(cover_wanted)} sum insured",
            status="done",
        ),
        PipelineStepView(
            key="catalog",
            label="Policy catalog",
            detail=f"{total} policies in catalog",
            status="done",
        ),
        PipelineStepView(
            key="eligibility",
            label="Eligibility filters",
            detail=(
                f"{eligible_count} eligible"
                if excluded_count == 0
                else _excluded_summary(excluded_reasons)
            ),
            status="done",
        ),
        PipelineStepView(
            key="policy_fit",
            label="Brochure fit scoring",
            detail=(
                f"Ranked {eligible_count} policies by cover, co-pay, waiting period, "
                f"room rent, and restoration; premium breaks ties within {FIT_TIE_BAND} band"
            ),
            status="done",
        ),
        PipelineStepView(
            key="experience",
            label="Customer experience",
            detail=(
                "Review tie-break applied on exact brochure-fit ties"
                if tie_break_applied
                else "Premium and brochure fit separated the leaders — no review tie-break"
            ),
            status="done",
        ),
        PipelineStepView(
            key="top_n",
            label="Final shortlist",
            detail=f"Top {top_n} policies selected for you",
            status="done",
        ),
    ]


def build_recommendation_confidence(
    *,
    profile_ranking_confidence: str,
    top: list[PolicyRecommendationView],
    tie_break_applied: bool,
) -> RecommendationConfidenceView:
    peer_count = sum(1 for item in top if item.equally_suitable)
    ranking_confidence = top[0].ranking_confidence if top else "HIGH"

    if profile_ranking_confidence == "UNCERTAIN" or ranking_confidence == "UNCERTAIN":
        return RecommendationConfidenceView(
            level="LOW",
            label="Low confidence",
            reason=(
                "Sparse customer-review evidence for your aspect priorities — "
                "treat ranking order as indicative, not definitive"
            ),
        )

    if peer_count >= 2:
        return RecommendationConfidenceView(
            level="MEDIUM",
            label="Medium confidence",
            reason=(
                f"{peer_count} policies share the same brochure-fit score — "
                "final order may reflect customer-review tie-break"
            ),
        )

    if tie_break_applied:
        return RecommendationConfidenceView(
            level="MEDIUM",
            label="Medium confidence",
            reason=(
                "Top policies had similar brochure fit; customer reviews "
                "helped decide the final order"
            ),
        )

    return RecommendationConfidenceView(
        level="HIGH",
        label="High confidence",
        reason="Clear brochure-fit separation among your top recommendations",
    )
