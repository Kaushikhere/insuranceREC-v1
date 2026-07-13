"""Detect and sort policy-fit ties — avoid false strict ranking."""

from __future__ import annotations

from app.services.policy_fit_scorer import PolicyFitResult

FIT_SCORE_TIE_EPSILON = 0.001


def policy_fits_equal(left: float, right: float, *, epsilon: float = FIT_SCORE_TIE_EPSILON) -> bool:
    return abs(left - right) <= epsilon


def sort_within_fit_ties(fits: list[PolicyFitResult]) -> list[PolicyFitResult]:
    """Within equal policy_fit groups, order by indicative premium (lower first)."""
    if not fits:
        return []

    grouped: list[PolicyFitResult] = []
    index = 0
    while index < len(fits):
        end = index + 1
        while end < len(fits) and policy_fits_equal(
            fits[index].policy_fit, fits[end].policy_fit
        ):
            end += 1
        chunk = list(fits[index:end])
        chunk.sort(
            key=lambda item: (
                item.policy.premium_indicative_annual is None,
                item.policy.premium_indicative_annual or 10**9,
                item.policy.policy_id,
            )
        )
        grouped.extend(chunk)
        index = end
    return grouped
