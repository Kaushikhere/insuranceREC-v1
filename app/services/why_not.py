"""
Per-policy 'lost because' diagnosis for ranked recommendations.

Lifted from scripts/audit_top10_lost_because.py for the recommend API + UI.
Weights are not tuned here — this only explains rank outcomes.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Protocol

from app.services.hybrid_recommender import FIT_TIE_BAND
from app.services.policy_fit_scorer import FEATURE_LABELS, PolicyFitFeature


class _FeatureScoreLike(Protocol):
    score: float | None

    @property
    def feature(self) -> Any: ...

    @property
    def feature_label(self) -> str: ...


class _RankedItemLike(Protocol):
    policy_fit: float
    feature_breakdown: Any

    @property
    def policy(self) -> Any: ...


@dataclass(frozen=True)
class WhyNotResult:
    lost_because: str
    lost_because_label: str
    similar_brochure_to: str | None = None
    is_duplicate_profile: bool = False


def _feature_key(fs: _FeatureScoreLike) -> str:
    feature = fs.feature
    if hasattr(feature, "value"):
        return str(feature.value)
    return str(feature)


def _feature_map(item: _RankedItemLike) -> dict[str, float | None]:
    return {_feature_key(fs): fs.score for fs in item.feature_breakdown}


def _feature_label(key: str) -> str:
    try:
        return FEATURE_LABELS[PolicyFitFeature(key)]
    except ValueError:
        return key.replace("_", " ").title()


def _diff_features(
    winner_map: dict[str, float | None],
    loser_map: dict[str, float | None],
) -> list[str]:
    gaps: list[tuple[float, str]] = []
    for key, w_score in winner_map.items():
        l_score = loser_map.get(key)
        if w_score is None or l_score is None:
            continue
        delta = w_score - l_score
        if delta > 0.001:
            label = _feature_label(key)
            gaps.append((delta, f"{label} ({l_score:.2f} vs {w_score:.2f})"))
    gaps.sort(reverse=True)
    return [g[1] for g in gaps[:4]]


def _premium(item: _RankedItemLike) -> int | None:
    policy = item.policy
    return getattr(policy, "premium_indicative_annual", None)


def _policy_name(item: _RankedItemLike) -> str:
    return str(item.policy.policy_name)


def _insurer(item: _RankedItemLike) -> str:
    return str(item.policy.insurer)


def diagnose_lost_because(ordered: list[_RankedItemLike], index: int) -> WhyNotResult:
    """Explain why the policy at `index` ranks below the one directly above it."""
    if index == 0:
        return WhyNotResult(
            lost_because="Winner",
            lost_because_label="Top match for your profile",
        )

    item = ordered[index]
    prev = ordered[index - 1]
    fit_gap = prev.policy_fit - item.policy_fit

    if fit_gap > FIT_TIE_BAND + 1e-9:
        gaps = _diff_features(_feature_map(prev), _feature_map(item))
        if gaps:
            technical = f"Lower fit (-{fit_gap:.3f}): " + "; ".join(gaps)
            label = (
                f"Lower brochure fit than {_policy_name(prev)} "
                f"(-{fit_gap:.3f}): " + "; ".join(gaps)
            )
        else:
            technical = f"Lower fit score (-{fit_gap:.3f})"
            label = f"Lower brochure fit than {_policy_name(prev)} (-{fit_gap:.3f})"
        return WhyNotResult(lost_because=technical, lost_because_label=label)

    if abs(prev.policy_fit - item.policy_fit) < 1e-9:
        prem_a = _premium(prev)
        prem_b = _premium(item)
        if prem_a is not None and prem_b is not None and prem_b > prem_a:
            technical = (
                f"Same fit ({item.policy_fit:.3f}); "
                f"higher premium (Rs {prem_b:,} vs Rs {prem_a:,})"
            )
            label = (
                f"Same brochure fit as {_policy_name(prev)}; "
                f"higher estimated premium (₹{prem_b:,} vs ₹{prem_a:,})"
            )
            return WhyNotResult(lost_because=technical, lost_because_label=label)

        if _insurer(prev) == _insurer(item):
            similar = _policy_name(prev)
            technical = (
                f"Same fit ({item.policy_fit:.3f}); "
                f"duplicate brochure annotation vs {similar}"
            )
            label = (
                f"Similar brochure profile to {similar} "
                f"(same insurer annotations)"
            )
            return WhyNotResult(
                lost_because=technical,
                lost_because_label=label,
                similar_brochure_to=similar,
                is_duplicate_profile=True,
            )

        technical = (
            f"Tied fit ({item.policy_fit:.3f}); "
            f"premium tie-break favored {_policy_name(prev)}"
        )
        label = (
            f"Tied brochure fit with {_policy_name(prev)}; "
            "ordered by estimated premium"
        )
        return WhyNotResult(lost_because=technical, lost_because_label=label)

    technical = (
        f"Within FIT_TIE_BAND; ordered after {_policy_name(prev)} on premium"
    )
    label = (
        f"Very close brochure fit to {_policy_name(prev)}; "
        "ordered by estimated premium"
    )
    return WhyNotResult(lost_because=technical, lost_because_label=label)


def explain_rankings(ordered: list[_RankedItemLike]) -> list[WhyNotResult]:
    return [diagnose_lost_because(ordered, i) for i in range(len(ordered))]
