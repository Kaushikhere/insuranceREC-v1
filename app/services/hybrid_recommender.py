"""
Day 5 / v2 — hybrid policy recommender.

Hierarchical pipeline:
  eligibility → policy-fit rank → value (indicative premium) within band
  → experience tie-break only on exact policy_fit ties → Top N + reasons + warnings

Rules (v2-engine):
  - Primary rank: policy_fit
  - Within FIT_TIE_BAND of top fit: cheaper indicative premium ranks higher
  - Experience reorders only when policy_fit is equal (epsilon), not the full band
  - Tie-break uses aspects with n > SPARSE_MAX_N; corpus-mismatch cells excluded
  - Completeness / budget_status / sparse warnings do not change scores
  - Experience is insurer-level (not plan-specific)
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from app.constants.canonical_aspects import CanonicalAspect
from app.constants.corpus_mismatch import CORPUS_MISMATCH_NOTICE, is_corpus_mismatch
from app.services.insurer_recommender import (
    ALL_ASPECTS,
    CUSTOMER_REPORTED_LABEL,
    SPARSE_MAX_N,
    SPARSE_WEIGHT_WARNING_THRESHOLD,
    AspectCell,
    load_insurer_aspect_matrix,
    normalize_weights,
)
from app.services.policy_eligibility import (
    BudgetStatus,
    ExcludedReason,
    PolicyRecord,
    filter_policies,
    load_policies,
)
from app.services.evidence_policy import (
    build_aspect_evidence_summaries,
    empty_eligible_guidance,
    profile_ranking_confidence,
    profile_weight_warnings,
    summaries_by_aspect,
)
from app.services.policy_fit_scorer import (
    PolicyFitResult,
    PolicyFitWeights,
    rank_policies_by_fit,
)
from app.services.fit_tie_groups import policy_fits_equal

FIT_TIE_BAND = 0.01
DEFAULT_TOP_N = 3
EXPERIENCE_SCOPE = "insurer"  # reviews are company-level, not plan-specific

RankingConfidence = Literal["HIGH", "UNCERTAIN"]


@dataclass(frozen=True)
class ExperienceAspectView:
    aspect: CanonicalAspect
    aspect_label: str
    score: float
    evidence_count: int
    sparse: bool
    used_in_tiebreak: bool
    corpus_mismatch: bool = False


@dataclass(frozen=True)
class HybridPolicyRecommendation:
    rank: int
    policy: PolicyRecord
    selected_cover: int
    policy_fit: float
    completeness: float
    budget_status: BudgetStatus
    experience_score: float | None
    experience_scope: str
    experience: tuple[ExperienceAspectView, ...]
    feature_breakdown: tuple
    reasons: tuple[str, ...]
    warnings: tuple[str, ...]
    ranking_confidence: RankingConfidence
    tie_break_applied: bool
    equally_suitable: bool = False
    fit_tier_peer_count: int = 1


@dataclass(frozen=True)
class ExcludedPolicyView:
    policy: PolicyRecord
    excluded_reason: ExcludedReason
    budget_status: BudgetStatus


@dataclass(frozen=True)
class HybridRecommendationResult:
    persona_name: str
    age: int
    cover_wanted: int
    budget_annual: int | None
    budget_strict: bool
    fit_tie_band: float
    experience_weights: dict[CanonicalAspect, float]
    profile_warnings: tuple[str, ...]
    profile_ranking_confidence: RankingConfidence
    empty_guidance: str | None
    top: tuple[HybridPolicyRecommendation, ...]
    rankings: tuple[HybridPolicyRecommendation, ...]
    excluded: tuple[ExcludedPolicyView, ...]


def default_experience_weights() -> dict[CanonicalAspect, float]:
    return {aspect: 1.0 for aspect in CanonicalAspect}


def experience_score_for_insurer(
    insurer: str,
    experience_weights: dict[CanonicalAspect, float],
    matrix: dict[str, dict[CanonicalAspect, AspectCell]],
    *,
    sparse_max_n: int = SPARSE_MAX_N,
) -> tuple[float | None, tuple[ExperienceAspectView, ...], bool]:
    """
    Sparse-aware experience score for tie-break.

    Returns (score_or_None, aspect_views, usable_for_tiebreak).
    Score is None when no aspect has n > sparse_max_n with positive weight.
    """
    cells = matrix.get(insurer)
    if cells is None:
        return None, (), False

    base_weights = normalize_weights(experience_weights)
    active = tuple(
        aspect
        for aspect in ALL_ASPECTS
        if cells[aspect].evidence_count > sparse_max_n
        and base_weights[aspect] > 0
        and not is_corpus_mismatch(insurer, aspect)
    )

    views: list[ExperienceAspectView] = []
    for aspect in ALL_ASPECTS:
        cell = cells[aspect]
        sparse = cell.evidence_count <= sparse_max_n
        mismatch = is_corpus_mismatch(insurer, aspect)
        views.append(
            ExperienceAspectView(
                aspect=aspect,
                aspect_label=cell.aspect_label,
                score=cell.avg_signed_score,
                evidence_count=cell.evidence_count,
                sparse=sparse,
                used_in_tiebreak=aspect in active,
                corpus_mismatch=mismatch,
            )
        )

    if not active:
        return None, tuple(views), False

    weight_sum = sum(base_weights[a] for a in active)
    score = sum(base_weights[a] * cells[a].avg_signed_score for a in active) / weight_sum
    return score, tuple(views), True


def _premium_sort_key(item: PolicyFitResult) -> tuple[bool, int, str]:
    premium = item.policy.premium_indicative_annual
    return (premium is None, premium or 10**9, item.policy.policy_id)


def apply_hierarchical_rank(
    fit_ranked: tuple[PolicyFitResult, ...],
    experience_weights: dict[CanonicalAspect, float],
    matrix: dict[str, dict[CanonicalAspect, AspectCell]],
    *,
    fit_tie_band: float = FIT_TIE_BAND,
    sparse_max_n: int = SPARSE_MAX_N,
) -> tuple[tuple[PolicyFitResult, ...], dict[str, float | None], bool, RankingConfidence]:
    """
    Hierarchical reorder within FIT_TIE_BAND: premium (value) then experience on exact ties.

    Returns:
      ordered_fits,
      experience_scores_by_policy_id,
      tie_break_applied,
      ranking_confidence
    """
    if not fit_ranked:
        return (), {}, False, "UNCERTAIN"

    top_fit = fit_ranked[0].policy_fit
    band_floor = top_fit - fit_tie_band

    in_band = [item for item in fit_ranked if item.policy_fit >= band_floor]
    out_of_band = [item for item in fit_ranked if item.policy_fit < band_floor]

    experience_by_id: dict[str, float | None] = {}
    for item in fit_ranked:
        score, _, _ = experience_score_for_insurer(
            item.policy.insurer,
            experience_weights,
            matrix,
            sparse_max_n=sparse_max_n,
        )
        experience_by_id[item.policy.policy_id] = score

    tie_break_applied = False
    ranking_confidence: RankingConfidence = "HIGH"

    if len(in_band) <= 1:
        return fit_ranked, experience_by_id, tie_break_applied, ranking_confidence

    value_sorted = sorted(
        in_band,
        key=lambda item: (-item.policy_fit, _premium_sort_key(item)),
    )

    final_band: list[PolicyFitResult] = []
    index = 0
    while index < len(value_sorted):
        end = index + 1
        while end < len(value_sorted) and policy_fits_equal(
            value_sorted[index].policy_fit, value_sorted[end].policy_fit
        ):
            end += 1
        chunk = value_sorted[index:end]
        if len(chunk) > 1:
            usable = any(
                experience_by_id.get(item.policy.policy_id) is not None for item in chunk
            )
            if usable:
                def experience_key(item: PolicyFitResult) -> float:
                    exp = experience_by_id.get(item.policy.policy_id)
                    return exp if exp is not None else float("-inf")

                reordered = sorted(chunk, key=experience_key, reverse=True)
                if [p.policy.policy_id for p in reordered] != [
                    p.policy.policy_id for p in chunk
                ]:
                    tie_break_applied = True
                chunk = reordered
            else:
                ranking_confidence = "UNCERTAIN"
        final_band.extend(chunk)
        index = end

    ordered = tuple(final_band + out_of_band)
    return ordered, experience_by_id, tie_break_applied, ranking_confidence


# Backward-compatible alias for scripts and tests.
apply_experience_tie_break = apply_hierarchical_rank


def _cover_reason(selected_cover: int, cover_wanted: int) -> str:
    if selected_cover == cover_wanted:
        return f"Selected cover ₹{selected_cover:,} matches requested minimum"
    return (
        f"Selected cover ₹{selected_cover:,} "
        f"(smallest slab ≥ requested ₹{cover_wanted:,})"
    )


def _build_recommendation(
    *,
    rank: int,
    fit: PolicyFitResult,
    cover_wanted: int,
    experience_score: float | None,
    experience_views: tuple[ExperienceAspectView, ...],
    tie_break_applied: bool,
    ranking_confidence: RankingConfidence,
    experience_weights: dict[CanonicalAspect, float],
    budget_annual: int | None = None,
    equally_suitable: bool = False,
    fit_tier_peer_count: int = 1,
    fit_tie_band: float = FIT_TIE_BAND,
) -> HybridPolicyRecommendation:
    reasons: list[str] = [
        f"Policy fit {fit.policy_fit:.2f} from known brochure features "
        f"(completeness {fit.completeness:.0%} — reliability only, not multiplied into rank)",
        _cover_reason(fit.selected_cover, cover_wanted),
    ]

    known_good = [
        f"{fs.feature_label}"
        for fs in fit.feature_breakdown
        if fs.known and fs.score is not None and fs.score >= 0.9
    ]
    if known_good:
        reasons.append("Strong on: " + ", ".join(known_good[:4]))

    if experience_score is not None:
        reasons.append(
            f"Insurer-level {CUSTOMER_REPORTED_LABEL} score {experience_score:+.3f} "
            f"(not plan-specific; only n>{SPARSE_MAX_N} aspects enter tie-break)"
        )
    else:
        reasons.append(
            "No usable insurer experience for tie-break "
            f"(all weighted aspects have n≤{SPARSE_MAX_N})"
        )

    if tie_break_applied:
        reasons.append(
            f"Order adjusted within FIT_TIE_BAND={fit_tie_band}: "
            "indicative premium first, then sparse-aware experience on exact fit ties"
        )

    warnings: list[str] = []
    for w in fit.warnings:
        warnings.append(w)
    if fit.budget_status == "UNKNOWN":
        if budget_annual is None:
            warnings.append(
                "Affordability unverified (no budget provided — premiums are indicative only)."
            )
        else:
            warnings.append("Affordability unverified (premium unknown or no budget given).")

    weights = normalize_weights(experience_weights)
    for view in experience_views:
        if view.corpus_mismatch and weights[view.aspect] > 0:
            warnings.append(
                f"{view.aspect_label}: {CUSTOMER_REPORTED_LABEL} excluded from tie-break "
                f"(corpus vs external validation mismatch)"
            )
        if view.evidence_count > SPARSE_MAX_N:
            continue
        if weights[view.aspect] < SPARSE_WEIGHT_WARNING_THRESHOLD:
            continue
        warnings.append(
            f"{view.aspect_label}: {CUSTOMER_REPORTED_LABEL} based on only "
            f"{view.evidence_count} review snippet(s) "
            f"(weight {weights[view.aspect]:.2f}) — insurer-level, interpret cautiously"
        )

    if any(v.corpus_mismatch for v in experience_views):
        warnings.append(CORPUS_MISMATCH_NOTICE)

    warnings.append(
        "Experience scores are insurer-level proxies, not ratings of this specific plan name"
    )

    return HybridPolicyRecommendation(
        rank=rank,
        policy=fit.policy,
        selected_cover=fit.selected_cover,
        policy_fit=fit.policy_fit,
        completeness=fit.completeness,
        budget_status=fit.budget_status,
        experience_score=experience_score,
        experience_scope=EXPERIENCE_SCOPE,
        experience=experience_views,
        feature_breakdown=fit.feature_breakdown,
        reasons=tuple(reasons),
        warnings=tuple(dict.fromkeys(warnings)),  # preserve order, drop dups
        ranking_confidence=ranking_confidence,
        tie_break_applied=tie_break_applied,
        equally_suitable=equally_suitable,
        fit_tier_peer_count=fit_tier_peer_count,
    )


def recommend_policies(
    *,
    age: int,
    cover_wanted: int,
    budget_annual: int | None = None,
    budget_strict: bool = False,
    policy_weights: PolicyFitWeights | None = None,
    experience_weights: dict[CanonicalAspect, float] | None = None,
    persona_name: str = "custom",
    top_n: int = DEFAULT_TOP_N,
    fit_tie_band: float = FIT_TIE_BAND,
    policies_csv: Path | None = None,
    aggregate_csv: Path | None = None,
) -> HybridRecommendationResult:
    """
    End-to-end hybrid recommendation: filter → policy-fit rank → hierarchical reorder.
    """
    policies = load_policies(policies_csv)
    matrix = load_insurer_aspect_matrix(aggregate_csv)
    exp_weights = experience_weights or default_experience_weights()
    evidence_summaries = summaries_by_aspect(build_aspect_evidence_summaries(matrix))
    profile_warnings = profile_weight_warnings(
        exp_weights, matrix=matrix, summaries=evidence_summaries
    )
    profile_confidence = profile_ranking_confidence(
        exp_weights, summaries=evidence_summaries
    )

    all_eligibility = filter_policies(
        policies,
        age=age,
        cover_wanted=cover_wanted,
        budget_annual=budget_annual,
        budget_strict=budget_strict,
    )
    eligible = tuple(r for r in all_eligibility if r.eligible)
    excluded = tuple(
        ExcludedPolicyView(
            policy=r.policy,
            excluded_reason=r.excluded_reason or "insufficient_cover",
            budget_status=r.budget_status,
        )
        for r in all_eligibility
        if not r.eligible
    )

    if not eligible:
        guidance = empty_eligible_guidance(
            budget_strict=budget_strict,
            excluded_count=len(excluded),
        )
        return HybridRecommendationResult(
            persona_name=persona_name,
            age=age,
            cover_wanted=cover_wanted,
            budget_annual=budget_annual,
            budget_strict=budget_strict,
            fit_tie_band=fit_tie_band,
            experience_weights=normalize_weights(exp_weights),
            profile_warnings=profile_warnings,
            profile_ranking_confidence=profile_confidence,
            empty_guidance=guidance,
            top=(),
            rankings=(),
            excluded=excluded,
        )

    fit_ranked = rank_policies_by_fit(
        eligible,
        cover_wanted=cover_wanted,
        budget_annual=budget_annual,
        weights=policy_weights,
    )

    ordered_fits, experience_by_id, tie_break_applied, tie_confidence = (
        apply_hierarchical_rank(
            fit_ranked,
            exp_weights,
            matrix,
            fit_tie_band=fit_tie_band,
        )
    )
    ordered_list = list(ordered_fits)

    combined_confidence: RankingConfidence = (
        "UNCERTAIN"
        if tie_confidence == "UNCERTAIN" or profile_confidence == "UNCERTAIN"
        else "HIGH"
    )

    # Per-policy experience views (for explanation)
    recommendations: list[HybridPolicyRecommendation] = []
    top_slice = ordered_list[:top_n]
    best_fit = max((item.policy_fit for item in top_slice), default=0.0)
    best_fit_peer_count = sum(
        1 for item in top_slice if policy_fits_equal(item.policy_fit, best_fit)
    )
    for idx, fit in enumerate(ordered_list, start=1):
        equally = (
            idx <= top_n
            and best_fit_peer_count >= 2
            and policy_fits_equal(fit.policy_fit, best_fit)
        )
        peers_in_top = best_fit_peer_count if equally else 1
        _, views, _ = experience_score_for_insurer(
            fit.policy.insurer,
            exp_weights,
            matrix,
        )
        recommendations.append(
            _build_recommendation(
                rank=idx,
                fit=fit,
                cover_wanted=cover_wanted,
                experience_score=experience_by_id.get(fit.policy.policy_id),
                experience_views=views,
                tie_break_applied=tie_break_applied and idx <= top_n,
                ranking_confidence=combined_confidence,
                experience_weights=exp_weights,
                budget_annual=budget_annual,
                equally_suitable=equally,
                fit_tier_peer_count=peers_in_top if idx <= top_n else 1,
                fit_tie_band=fit_tie_band,
            )
        )

    rankings = tuple(recommendations)
    return HybridRecommendationResult(
        persona_name=persona_name,
        age=age,
        cover_wanted=cover_wanted,
        budget_annual=budget_annual,
        budget_strict=budget_strict,
        fit_tie_band=fit_tie_band,
        experience_weights=normalize_weights(exp_weights),
        profile_warnings=profile_warnings,
        profile_ranking_confidence=profile_confidence,
        empty_guidance=None,
        top=rankings[:top_n],
        rankings=rankings,
        excluded=excluded,
    )
