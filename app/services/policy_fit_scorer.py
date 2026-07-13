"""
Day 4 — policy fit scoring (ranking) separate from completeness (reliability).

Policy Fit  = sum(w_f * score_f) / sum(w_f for known features only)
Completeness = known_requested_features / total_requested_features

Forbidden: policy_fit * completeness (never multiply).
UNKNOWN features are skipped — not scored as 0.5.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Literal

from app.services.policy_eligibility import (
    BudgetStatus,
    PolicyEligibilityResult,
    PolicyRecord,
)

COMPLETENESS_WARNING_THRESHOLD = 0.6
COVER_EXACT_MATCH_SCORE = 1.0
COVER_OVER_SLAB_SCORE = 0.8
COVER_HIGH_OVER_SLAB_SCORE = 0.72
COVER_EXTREME_OVER_SLAB_SCORE = 0.65

FeatureWarning = Literal["LIMITED_DATA"]


class PolicyFitFeature(str, Enum):
    COVER_MATCH = "cover_match"
    NO_CO_PAY = "no_co_pay"
    PED_WAITING = "ped_waiting"
    NAMED_AILMENT_WAITING = "named_ailment_waiting"
    ROOM_RENT = "room_rent"
    RESTORATION = "restoration"
    PREMIUM_FIT = "premium_fit"


FEATURE_LABELS: dict[PolicyFitFeature, str] = {
    PolicyFitFeature.COVER_MATCH: "Cover match",
    PolicyFitFeature.NO_CO_PAY: "No co-pay",
    PolicyFitFeature.PED_WAITING: "PED waiting period",
    PolicyFitFeature.NAMED_AILMENT_WAITING: "Named ailment waiting",
    PolicyFitFeature.ROOM_RENT: "Room rent",
    PolicyFitFeature.RESTORATION: "Restoration benefit",
    PolicyFitFeature.PREMIUM_FIT: "Premium affordability",
}


@dataclass(frozen=True)
class PolicyFitWeights:
    cover_match: float = 1.0
    no_co_pay: float = 1.0
    ped_waiting: float = 1.0
    named_ailment_waiting: float = 0.5
    room_rent: float = 1.0
    restoration: float = 1.0
    premium_fit: float = 0.0

    def as_dict(self) -> dict[PolicyFitFeature, float]:
        return {
            PolicyFitFeature.COVER_MATCH: self.cover_match,
            PolicyFitFeature.NO_CO_PAY: self.no_co_pay,
            PolicyFitFeature.PED_WAITING: self.ped_waiting,
            PolicyFitFeature.NAMED_AILMENT_WAITING: self.named_ailment_waiting,
            PolicyFitFeature.ROOM_RENT: self.room_rent,
            PolicyFitFeature.RESTORATION: self.restoration,
            PolicyFitFeature.PREMIUM_FIT: self.premium_fit,
        }


@dataclass(frozen=True)
class FeatureScore:
    feature: PolicyFitFeature
    feature_label: str
    weight: float
    score: float | None
    known: bool


@dataclass(frozen=True)
class PolicyFitResult:
    policy: PolicyRecord
    selected_cover: int
    budget_status: BudgetStatus
    policy_fit: float
    completeness: float
    missing_features: tuple[PolicyFitFeature, ...]
    feature_breakdown: tuple[FeatureScore, ...]
    warnings: tuple[FeatureWarning, ...]


def _active_weights(weights: PolicyFitWeights) -> dict[PolicyFitFeature, float]:
    raw = weights.as_dict()
    active = {feature: w for feature, w in raw.items() if w > 0}
    if not active:
        return {feature: 1.0 for feature in PolicyFitFeature if feature != PolicyFitFeature.PREMIUM_FIT}
    total = sum(active.values())
    return {feature: w / total for feature, w in active.items()}


def score_cover_match(selected_cover: int, cover_wanted: int) -> float:
    if selected_cover == cover_wanted:
        return COVER_EXACT_MATCH_SCORE
    if selected_cover > cover_wanted:
        ratio = selected_cover / cover_wanted
        if ratio >= 2.0:
            return COVER_EXTREME_OVER_SLAB_SCORE
        if ratio >= 1.5:
            return COVER_HIGH_OVER_SLAB_SCORE
        return COVER_OVER_SLAB_SCORE
    return 0.0


def score_no_co_pay(co_pay_pct: int) -> float:
    return max(0.0, 1.0 - co_pay_pct / 100.0)


def score_ped_waiting(ped_waiting_years: int) -> float:
    """Shorter PED waiting is better; 2y = 1.0, 3y = 0.75, 4y = 0.5."""
    if ped_waiting_years <= 2:
        return 1.0
    return max(0.0, 1.0 - 0.25 * (ped_waiting_years - 2))


def score_named_ailment_waiting(named_ailment_waiting_years: int) -> float:
    """Shorter named-ailment waiting is better; 1y = 1.0, 2y = 0.9, 3y+ lower."""
    if named_ailment_waiting_years <= 1:
        return 1.0
    if named_ailment_waiting_years == 2:
        return 0.9
    return max(0.0, 0.9 - 0.15 * (named_ailment_waiting_years - 2))


def score_room_rent(room_rent_limit: str) -> float | None:
    normalized = room_rent_limit.strip().upper()
    if normalized in {"ANY_ROOM", "ACTUALS", "ACTUALS_NO_SUBLIMIT"}:
        return 1.0
    if normalized in {"SINGLE_PRIVATE", "SINGLE_PRIVATE_AC"}:
        return 0.85
    if normalized in {"SHARED", "SHARED_ROOM"}:
        return 0.7
    if normalized in {"GENERAL_WARD", "CAPPED"}:
        return 0.5
    if normalized in {"", "UNKNOWN"}:
        return None
    return 0.6


def score_restoration(restoration_benefit: str) -> float | None:
    normalized = restoration_benefit.strip().upper()
    if not normalized or normalized == "UNKNOWN":
        return None
    if "UNLIMITED" in normalized or "REASSURE_PLUS" in normalized:
        return 1.0
    if "ONCE" in normalized or "LIMITED" in normalized:
        return 0.6
    return 0.8


def score_premium_fit(
    premium_indicative_annual: int | None,
    budget_annual: int | None,
) -> float | None:
    if premium_indicative_annual is None or budget_annual is None:
        return None
    if premium_indicative_annual <= 0 or budget_annual <= 0:
        return None
    if premium_indicative_annual > budget_annual:
        return 0.0
    headroom_ratio = (budget_annual - premium_indicative_annual) / budget_annual
    return min(1.0, 0.7 + 0.3 * headroom_ratio)


def _feature_value(
    feature: PolicyFitFeature,
    policy: PolicyRecord,
    *,
    selected_cover: int,
    cover_wanted: int,
    budget_annual: int | None,
) -> float | None:
    if feature == PolicyFitFeature.COVER_MATCH:
        return score_cover_match(selected_cover, cover_wanted)
    if feature == PolicyFitFeature.NO_CO_PAY:
        return score_no_co_pay(policy.co_pay_pct)
    if feature == PolicyFitFeature.PED_WAITING:
        return score_ped_waiting(policy.ped_waiting_years)
    if feature == PolicyFitFeature.NAMED_AILMENT_WAITING:
        return score_named_ailment_waiting(policy.named_ailment_waiting_years)
    if feature == PolicyFitFeature.ROOM_RENT:
        return score_room_rent(policy.room_rent_limit)
    if feature == PolicyFitFeature.RESTORATION:
        return score_restoration(policy.restoration_benefit)
    if feature == PolicyFitFeature.PREMIUM_FIT:
        return score_premium_fit(policy.premium_indicative_annual, budget_annual)
    raise ValueError(f"Unsupported feature: {feature}")


def score_policy_fit(
    eligibility: PolicyEligibilityResult,
    *,
    cover_wanted: int,
    budget_annual: int | None = None,
    weights: PolicyFitWeights | None = None,
) -> PolicyFitResult:
    if not eligibility.eligible or eligibility.selected_cover is None:
        raise ValueError("Cannot score ineligible policy")

    policy = eligibility.policy
    selected_cover = eligibility.selected_cover
    normalized = _active_weights(weights or PolicyFitWeights())

    breakdown: list[FeatureScore] = []
    missing: list[PolicyFitFeature] = []
    weighted_sum = 0.0
    weight_denominator = 0.0
    requested_count = len(normalized)
    known_count = 0

    for feature, weight in normalized.items():
        value = _feature_value(
            feature,
            policy,
            selected_cover=selected_cover,
            cover_wanted=cover_wanted,
            budget_annual=budget_annual,
        )
        known = value is not None
        if known:
            known_count += 1
            weighted_sum += weight * value
            weight_denominator += weight
        else:
            missing.append(feature)

        breakdown.append(
            FeatureScore(
                feature=feature,
                feature_label=FEATURE_LABELS[feature],
                weight=weight,
                score=value,
                known=known,
            )
        )

    if weight_denominator == 0:
        policy_fit = 0.0
    else:
        policy_fit = weighted_sum / weight_denominator

    completeness = known_count / requested_count if requested_count else 0.0
    warnings: list[FeatureWarning] = []
    if completeness < COMPLETENESS_WARNING_THRESHOLD:
        warnings.append("LIMITED_DATA")

    return PolicyFitResult(
        policy=policy,
        selected_cover=selected_cover,
        budget_status=eligibility.budget_status,
        policy_fit=policy_fit,
        completeness=completeness,
        missing_features=tuple(missing),
        feature_breakdown=tuple(breakdown),
        warnings=tuple(warnings),
    )


def rank_policies_by_fit(
    eligible_results: tuple[PolicyEligibilityResult, ...] | list[PolicyEligibilityResult],
    *,
    cover_wanted: int,
    budget_annual: int | None = None,
    weights: PolicyFitWeights | None = None,
) -> tuple[PolicyFitResult, ...]:
    scored = [
        score_policy_fit(
            result,
            cover_wanted=cover_wanted,
            budget_annual=budget_annual,
            weights=weights,
        )
        for result in eligible_results
        if result.eligible and result.selected_cover is not None
    ]
    return tuple(sorted(scored, key=lambda r: r.policy_fit, reverse=True))
