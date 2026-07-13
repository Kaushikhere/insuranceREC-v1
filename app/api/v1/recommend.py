"""
Day 6 — hybrid recommendation API (no DB; CSV-backed engine).
"""

from __future__ import annotations

from pathlib import Path
from typing import Literal

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import FileResponse

from app.core.config import settings
from app.core.rate_limit import RECOMMEND_RATE_LIMIT, limiter
from app.schemas.recommendation import (
    AspectEvidenceOption,
    CompareRequest,
    ExcludedPolicyViewModel,
    ExperienceAspectViewModel,
    FeatureScoreView,
    HeadToHeadView,
    PolicyComparisonView,
    PolicyRecommendationView,
    PolicySummary,
    RecommendMeta,
    RecommendOptionsResponse,
    RecommendRequest,
    RecommendResponse,
    RegulatorFactView,
    aspect_options,
)
from app.services.evidence_policy import build_aspect_evidence_summaries
from app.services.explainability import (
    build_explainability_pipeline,
    build_recommendation_confidence,
)
from app.services.hybrid_recommender import (
    DEFAULT_TOP_N,
    FIT_TIE_BAND,
    HybridPolicyRecommendation,
    HybridRecommendationResult,
    recommend_policies,
)
from app.services.insurer_recommender import SPARSE_MAX_N
from app.services.irdai_context import (
    REGULATOR_DISCLAIMER,
    facts_for_insurers,
    load_regulator_facts,
)
from app.services.recommendation_presenter import (
    build_head_to_head,
    build_policy_comparison,
    build_policy_display,
    humanize_excluded_reason,
    humanize_profile_warnings,
)

router = APIRouter(prefix=settings.api_v1_prefix, tags=["recommendations"])

STATIC_DIR = Path(__file__).resolve().parents[2] / "static"
COVER_OPTIONS = (
    500_000,
    750_000,
    1_000_000,
    1_200_000,
    1_500_000,
    2_000_000,
    2_500_000,
    5_000_000,
    10_000_000,
)


def _regulator_fact_views(insurers: set[str] | frozenset[str]) -> list[RegulatorFactView]:
    return [RegulatorFactView(**row) for row in facts_for_insurers(insurers)]


def _all_regulator_fact_views() -> list[RegulatorFactView]:
    return [RegulatorFactView(**fact.to_dict()) for fact in load_regulator_facts()]


def _policy_summary(rec: HybridPolicyRecommendation) -> PolicySummary:
    p = rec.policy
    return PolicySummary(
        policy_id=p.policy_id,
        policy_name=p.policy_name,
        insurer=p.insurer,
        co_pay_pct=p.co_pay_pct,
        ped_waiting_years=p.ped_waiting_years,
        room_rent_limit=p.room_rent_limit,
        restoration_benefit=p.restoration_benefit,
        source_url=p.source_url or None,
    )


def _serialize_recommendation(rec: HybridPolicyRecommendation) -> PolicyRecommendationView:
    return PolicyRecommendationView(
        rank=rec.rank,
        policy=_policy_summary(rec),
        selected_cover=rec.selected_cover,
        policy_fit=rec.policy_fit,
        completeness=rec.completeness,
        budget_status=rec.budget_status,
        experience_score=rec.experience_score,
        experience_scope=rec.experience_scope,
        experience=[
            ExperienceAspectViewModel(
                aspect=v.aspect.value,
                aspect_label=v.aspect_label,
                score=v.score,
                evidence_count=v.evidence_count,
                sparse=v.sparse,
                used_in_tiebreak=v.used_in_tiebreak,
                corpus_mismatch=v.corpus_mismatch,
            )
            for v in rec.experience
        ],
        feature_breakdown=[
            FeatureScoreView(
                feature=fs.feature.value,
                feature_label=fs.feature_label,
                weight=fs.weight,
                score=fs.score,
                known=fs.known,
            )
            for fs in rec.feature_breakdown
        ],
        reasons=list(rec.reasons),
        warnings=list(rec.warnings),
        ranking_confidence=rec.ranking_confidence,
        tie_break_applied=rec.tie_break_applied,
        equally_suitable=rec.equally_suitable,
        fit_tier_peer_count=rec.fit_tier_peer_count,
    )


def _apply_presentation(
    response: RecommendResponse,
    *,
    mode: Literal["demo", "developer"],
    experience_weights: dict[str, float] | None,
) -> RecommendResponse:
    source_urls = {item.policy.policy_id: item.policy.source_url for item in response.top}

    if mode == "demo":
        response.meta.fit_tie_band = None
        response.meta.experience_weights = None
        response.meta.profile_warnings = humanize_profile_warnings(
            response.meta.profile_warnings
        )
        shown = len(response.top)
        if response.meta.eligible_count == 0:
            response.meta.status_summary = (
                "No plans match your profile"
                + (
                    f" · {response.meta.excluded_count} excluded"
                    if response.meta.excluded_count
                    else ""
                )
            )
        else:
            response.meta.status_summary = (
                f"{response.meta.eligible_count} plans match your profile"
                f" · Showing the best {shown}"
                + (
                    f" · {response.meta.excluded_count} excluded"
                    if response.meta.excluded_count
                    else ""
                )
            )
        for item in response.top:
            item.display = build_policy_display(
                item,
                source_url=source_urls.get(item.policy.policy_id),
            )
        for item in response.rankings:
            if item.display is None:
                item.display = build_policy_display(
                    item,
                    source_url=item.policy.source_url,
                )
        for ex in response.excluded:
            ex.excluded_reason_label = humanize_excluded_reason(ex.excluded_reason)
    else:
        shown = len(response.top)
        response.meta.status_summary = (
            f"{response.meta.eligible_count} eligible, "
            f"{response.meta.excluded_count} excluded, "
            f"showing top {shown}, "
            f"fit_tie_band={response.meta.fit_tie_band}"
        )

    if len(response.top) >= 2:
        response.head_to_head = build_head_to_head(
            response.top[0],
            response.top[1],
            experience_weights=experience_weights,
        )
    response.meta.presentation_mode = mode
    return response


def _serialize_result(
    result: HybridRecommendationResult,
    *,
    mode: Literal["demo", "developer"] = "demo",
) -> RecommendResponse:
    rankings = [_serialize_recommendation(rec) for rec in result.rankings]
    top = [_serialize_recommendation(rec) for rec in result.top]
    excluded = [
        ExcludedPolicyViewModel(
            policy_id=item.policy.policy_id,
            policy_name=item.policy.policy_name,
            insurer=item.policy.insurer,
            excluded_reason=item.excluded_reason,
            budget_status=item.budget_status,
        )
        for item in result.excluded
    ]
    exp_weights = {
        aspect.value: weight for aspect, weight in result.experience_weights.items()
    }
    insurers = {rec.policy.insurer for rec in result.top}
    equally_suitable_count = sum(1 for rec in result.top if rec.equally_suitable)
    tie_break_applied = any(rec.tie_break_applied for rec in result.top)
    fit_tie_notice = None
    if equally_suitable_count >= 2:
        fit_tie_notice = (
            f"{equally_suitable_count} top policies share the same brochure-fit score; "
            "order may reflect customer-review tie-break."
        )
    excluded_reasons = [item.excluded_reason for item in result.excluded]
    pipeline = build_explainability_pipeline(
        age=result.age,
        cover_wanted=result.cover_wanted,
        eligible_count=len(result.rankings),
        excluded_count=len(result.excluded),
        excluded_reasons=excluded_reasons,
        tie_break_applied=tie_break_applied,
        top_n=len(result.top),
    )
    confidence = build_recommendation_confidence(
        profile_ranking_confidence=result.profile_ranking_confidence,
        top=top,
        tie_break_applied=tie_break_applied,
    )
    meta = RecommendMeta(
        persona_name=result.persona_name,
        age=result.age,
        cover_wanted=result.cover_wanted,
        budget_annual=result.budget_annual,
        budget_strict=result.budget_strict,
        fit_tie_band=result.fit_tie_band,
        eligible_count=len(result.rankings),
        excluded_count=len(result.excluded),
        experience_weights=exp_weights,
        presentation_mode=mode,
        profile_warnings=list(result.profile_warnings),
        profile_ranking_confidence=result.profile_ranking_confidence,
        empty_guidance=result.empty_guidance,
        fit_tie_notice=fit_tie_notice,
        equally_suitable_count=equally_suitable_count,
        explainability_pipeline=pipeline,
        recommendation_confidence=confidence,
        regulator_facts=_regulator_fact_views(insurers),
        regulator_disclaimer=REGULATOR_DISCLAIMER,
    )
    response = RecommendResponse(meta=meta, top=top, rankings=rankings, excluded=excluded)
    return _apply_presentation(response, mode=mode, experience_weights=exp_weights)


def _run_recommend(body: RecommendRequest) -> HybridRecommendationResult:
    experience_weights = None
    if body.experience_weights is not None:
        experience_weights = body.experience_weights.to_canonical_dict()
    return recommend_policies(
        age=body.age,
        cover_wanted=body.cover_wanted,
        budget_annual=body.budget_annual,
        budget_strict=body.budget_strict,
        experience_weights=experience_weights,
        persona_name=body.persona_name,
        top_n=body.top_n,
    )


@router.get("/recommend/options", response_model=RecommendOptionsResponse)
def recommend_options() -> RecommendOptionsResponse:
    """Form metadata: aspect labels, corpus evidence stats, common cover slabs."""
    evidence = [
        AspectEvidenceOption(**summary.to_option_dict())
        for summary in build_aspect_evidence_summaries()
    ]
    return RecommendOptionsResponse(
        aspects=aspect_options(),
        aspect_evidence=evidence,
        cover_options=list(COVER_OPTIONS),
        default_top_n=DEFAULT_TOP_N,
        sparse_max_n=SPARSE_MAX_N,
        regulator_facts=_all_regulator_fact_views(),
        regulator_disclaimer=REGULATOR_DISCLAIMER,
    )


@router.post("/recommend", response_model=RecommendResponse)
@limiter.limit(RECOMMEND_RATE_LIMIT)
def recommend(request: Request, body: RecommendRequest) -> RecommendResponse:
    """
    Hybrid policy recommendation with demo or developer presentation.

    Demo mode hides internal tie-band and raw experience decimals; adds
    head-to-head explanation and human-readable labels.
    """
    result = _run_recommend(body)
    return _serialize_result(result, mode=body.presentation_mode)


@router.post("/recommend/compare", response_model=PolicyComparisonView)
@limiter.limit(RECOMMEND_RATE_LIMIT)
def compare_policies(request: Request, body: CompareRequest) -> PolicyComparisonView:
    """Side-by-side comparison of two policies for the same user profile."""
    if body.policy_a_id == body.policy_b_id:
        raise HTTPException(status_code=400, detail="Choose two different policies")

    experience_weights = None
    if body.experience_weights is not None:
        experience_weights = body.experience_weights.to_canonical_dict()

    result = recommend_policies(
        age=body.age,
        cover_wanted=body.cover_wanted,
        budget_annual=body.budget_annual,
        budget_strict=body.budget_strict,
        experience_weights=experience_weights,
        persona_name="compare",
        top_n=DEFAULT_TOP_N,
    )
    by_id = {rec.policy.policy_id: _serialize_recommendation(rec) for rec in result.rankings}
    a = by_id.get(body.policy_a_id)
    b = by_id.get(body.policy_b_id)
    if a is None or b is None:
        raise HTTPException(
            status_code=404,
            detail="One or both policies are not eligible for this profile",
        )
    urls = {
        body.policy_a_id: a.policy.source_url,
        body.policy_b_id: b.policy.source_url,
    }
    return build_policy_comparison(a, b, source_urls=urls)


@router.get("/recommend/page")
def recommend_page() -> FileResponse:
    """Browser UI with demo-mode human labels and policy comparison."""
    html_path = STATIC_DIR / "recommend.html"
    return FileResponse(html_path, media_type="text/html")
