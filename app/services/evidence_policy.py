"""
Corpus-level evidence policy for sparse aspect handling.

Grounded in insurer_aspect_evidence_audit.csv / aggregate CSV (7/30 SPARSE cells).
"""

from __future__ import annotations

from dataclasses import dataclass

from app.constants.canonical_aspects import (
    ALL_ASPECTS,
    CANONICAL_ASPECT_LABELS,
    CanonicalAspect,
)
from app.services.insurer_recommender import (
    CUSTOMER_REPORTED_LABEL,
    SPARSE_MAX_N,
    SPARSE_WEIGHT_WARNING_THRESHOLD,
    load_insurer_aspect_matrix,
    normalize_weights,
)


@dataclass(frozen=True)
class AspectEvidenceSummary:
    aspect: CanonicalAspect
    aspect_label: str
    min_n: int
    max_n: int
    median_n: float
    sparse_cell_count: int
    insurer_count: int
    globally_sparse: bool
    tiebreak_usable: bool

    def to_option_dict(self) -> dict:
        return {
            "key": self.aspect.value,
            "label": self.aspect_label,
            "min_n": self.min_n,
            "max_n": self.max_n,
            "median_n": self.median_n,
            "sparse_cell_count": self.sparse_cell_count,
            "globally_sparse": self.globally_sparse,
            "tiebreak_usable": self.tiebreak_usable,
            "evidence_note": self.evidence_note(),
        }

    def evidence_note(self) -> str:
        if self.globally_sparse:
            return (
                f"Limited corpus evidence (max {self.max_n} snippets per insurer). "
                "Cannot influence review tie-break."
            )
        if self.sparse_cell_count > 0:
            return (
                f"Mixed evidence ({self.sparse_cell_count}/{self.insurer_count} insurers sparse). "
                f"Tie-break uses cells with >{SPARSE_MAX_N} snippets only."
            )
        return f"Reasonable evidence (>{SPARSE_MAX_N} snippets per insurer)."


def build_aspect_evidence_summaries(
    matrix: dict | None = None,
) -> tuple[AspectEvidenceSummary, ...]:
    data = matrix or load_insurer_aspect_matrix()
    summaries: list[AspectEvidenceSummary] = []

    for aspect in ALL_ASPECTS:
        counts = [data[insurer][aspect].evidence_count for insurer in data]
        counts_sorted = sorted(counts)
        mid = len(counts_sorted) // 2
        if len(counts_sorted) % 2:
            median = float(counts_sorted[mid])
        else:
            median = (counts_sorted[mid - 1] + counts_sorted[mid]) / 2.0
        sparse_cells = sum(1 for n in counts if n <= SPARSE_MAX_N)
        max_n = max(counts)
        summaries.append(
            AspectEvidenceSummary(
                aspect=aspect,
                aspect_label=CANONICAL_ASPECT_LABELS[aspect],
                min_n=min(counts),
                max_n=max_n,
                median_n=median,
                sparse_cell_count=sparse_cells,
                insurer_count=len(counts),
                globally_sparse=max_n <= SPARSE_MAX_N,
                tiebreak_usable=max_n > SPARSE_MAX_N,
            )
        )
    return tuple(summaries)


def summaries_by_aspect(
    summaries: tuple[AspectEvidenceSummary, ...] | None = None,
) -> dict[CanonicalAspect, AspectEvidenceSummary]:
    items = summaries or build_aspect_evidence_summaries()
    return {s.aspect: s for s in items}


def profile_weight_warnings(
    raw_weights: dict[CanonicalAspect, float],
    *,
    matrix: dict | None = None,
    summaries: dict[CanonicalAspect, AspectEvidenceSummary] | None = None,
) -> tuple[str, ...]:
    """Warnings when user heavily weights aspects that cannot drive tie-break."""
    weights = normalize_weights(raw_weights)
    by_aspect = summaries or summaries_by_aspect()
    warnings: list[str] = []

    for aspect in ALL_ASPECTS:
        w = weights[aspect]
        if w < SPARSE_WEIGHT_WARNING_THRESHOLD:
            continue
        summary = by_aspect[aspect]
        if summary.tiebreak_usable:
            continue
        warnings.append(
            f"You prioritized {summary.aspect_label}, but {CUSTOMER_REPORTED_LABEL} "
            f"has only {summary.min_n}–{summary.max_n} snippets per insurer in our corpus. "
            f"This priority did not change ranking (brochure fit still decides)."
        )

    usable_weight = sum(
        weights[a] for a in ALL_ASPECTS if by_aspect[a].tiebreak_usable and weights[a] > 0
    )
    if usable_weight <= 0:
        warnings.append(
            "Your review priorities rely only on aspects with insufficient evidence "
            f"(≤{SPARSE_MAX_N} snippets per insurer). Rankings use brochure fit only."
        )

    return tuple(dict.fromkeys(warnings))


def profile_ranking_confidence(
    raw_weights: dict[CanonicalAspect, float],
    *,
    summaries: dict[CanonicalAspect, AspectEvidenceSummary] | None = None,
) -> str:
    """HIGH unless user weights are dominated by non-tiebreak aspects."""
    weights = normalize_weights(raw_weights)
    by_aspect = summaries or summaries_by_aspect()

    dominant_sparse = sum(
        weights[a]
        for a in ALL_ASPECTS
        if weights[a] >= SPARSE_WEIGHT_WARNING_THRESHOLD and not by_aspect[a].tiebreak_usable
    )
    dominant_usable = sum(
        weights[a]
        for a in ALL_ASPECTS
        if weights[a] >= SPARSE_WEIGHT_WARNING_THRESHOLD and by_aspect[a].tiebreak_usable
    )

    if dominant_usable <= 0 and dominant_sparse > 0:
        return "UNCERTAIN"
    if dominant_sparse >= 0.5 and dominant_usable < dominant_sparse:
        return "UNCERTAIN"
    return "HIGH"


def empty_eligible_guidance(*, budget_strict: bool, excluded_count: int) -> str | None:
    if not budget_strict:
        return None
    return (
        "No policies matched strict budget because premiums are unknown in our catalog. "
        "Turn off strict budget or remove the budget cap to see brochure-fit rankings."
    )
