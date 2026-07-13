"""
Phase 2A — pure weighted insurer experience baseline (frozen Day 1).

R_i = sum_a (w_a * s_{i,a})

- w_a: user aspect weights (normalized to sum 1)
- s_{i,a}: customer-reported experience from canonical Gemini v3 aggregate CSV
- No MIN_N gate in ranking; sparse cells get warnings when heavily weighted
- rank_insurers_sparse_excluded() is diagnostic only (Phase 2B stress test)
"""

from __future__ import annotations

import csv
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from app.constants.canonical_aspects import CANONICAL_ASPECT_LABELS, CanonicalAspect
from app.constants.sentiment_policy import PRIMARY_INSURER_AGGREGATE, processed_path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
ALL_ASPECTS: tuple[CanonicalAspect, ...] = tuple(CanonicalAspect)

# Grounded in evidence audit (7/30 SPARSE) and Phase 2B (4/7 persona flips).
SPARSE_MAX_N = 5
SPARSE_WEIGHT_WARNING_THRESHOLD = 0.20
DEFAULT_TOP_N = 3

EvidenceStrength = Literal["SPARSE", "OK"]
CUSTOMER_REPORTED_LABEL = "customer-reported experience"


@dataclass(frozen=True)
class AspectCell:
    aspect: CanonicalAspect
    aspect_label: str
    avg_signed_score: float
    evidence_count: int


@dataclass(frozen=True)
class InsurerScore:
    insurer: str
    total_score: float
    aspect_breakdown: tuple[AspectCell, ...]


@dataclass(frozen=True)
class RecommendationResult:
    persona_name: str
    weights: dict[CanonicalAspect, float]
    rankings: tuple[InsurerScore, ...]


@dataclass(frozen=True)
class RecommendationWarning:
    insurer: str
    aspect: CanonicalAspect
    aspect_label: str
    review_score: float
    evidence_count: int
    normalized_weight: float
    message: str


@dataclass(frozen=True)
class InsurerRecommendation:
    """Production-facing insurer recommendation (Day 1 freeze)."""

    persona_name: str
    weights: dict[CanonicalAspect, float]
    top3: tuple[InsurerScore, ...]
    warnings: tuple[RecommendationWarning, ...]
    rankings: tuple[InsurerScore, ...]


def evidence_strength(evidence_count: int, *, sparse_max_n: int = SPARSE_MAX_N) -> EvidenceStrength:
    return "SPARSE" if evidence_count <= sparse_max_n else "OK"


def _default_aggregate_path() -> Path:
    return processed_path(PROJECT_ROOT, PRIMARY_INSURER_AGGREGATE)


def load_insurer_aspect_matrix(
    aggregate_csv: Path | None = None,
) -> dict[str, dict[CanonicalAspect, AspectCell]]:
    path = aggregate_csv or _default_aggregate_path()
    matrix: dict[str, dict[CanonicalAspect, AspectCell]] = {}

    with path.open(encoding="utf-8", newline="") as fh:
        for row in csv.DictReader(fh):
            insurer = row["insurer"]
            aspect = CanonicalAspect(row["aspect"])
            cell = AspectCell(
                aspect=aspect,
                aspect_label=row["aspect_label"],
                avg_signed_score=float(row["avg_signed_score"]),
                evidence_count=int(row["review_aspect_count"]),
            )
            matrix.setdefault(insurer, {})[aspect] = cell

    return matrix


def normalize_weights(raw_weights: dict[CanonicalAspect, float]) -> dict[CanonicalAspect, float]:
    missing = set(ALL_ASPECTS) - set(raw_weights)
    if missing:
        names = ", ".join(sorted(a.value for a in missing))
        raise ValueError(f"Missing weights for aspects: {names}")

    total = sum(raw_weights[a] for a in ALL_ASPECTS)
    if total <= 0:
        raise ValueError("At least one aspect weight must be positive")

    return {aspect: raw_weights[aspect] / total for aspect in ALL_ASPECTS}


def _renormalize_over_aspects(
    weights: dict[CanonicalAspect, float],
    active: tuple[CanonicalAspect, ...],
) -> dict[CanonicalAspect, float]:
    total = sum(weights[a] for a in active)
    if total <= 0:
        raise ValueError("No positive weight on active aspects")
    return {aspect: (weights[aspect] / total if aspect in active else 0.0) for aspect in ALL_ASPECTS}


def rank_insurers_sparse_excluded(
    raw_weights: dict[CanonicalAspect, float],
    *,
    persona_name: str = "custom",
    aggregate_csv: Path | None = None,
    sparse_max_n: int = 5,
) -> RecommendationResult:
    """
    Experimental stress test: per insurer, drop aspects with n <= sparse_max_n
    and renormalize persona weights over remaining aspects only.
    """
    base_weights = normalize_weights(raw_weights)
    matrix = load_insurer_aspect_matrix(aggregate_csv)

    scored: list[InsurerScore] = []
    for insurer, cells in matrix.items():
        active = tuple(a for a in ALL_ASPECTS if cells[a].evidence_count > sparse_max_n)
        if not active:
            scored.append(
                InsurerScore(
                    insurer=insurer,
                    total_score=0.0,
                    aspect_breakdown=tuple(cells[a] for a in ALL_ASPECTS),
                )
            )
            continue

        weights = _renormalize_over_aspects(base_weights, active)
        breakdown: list[AspectCell] = []
        total = 0.0
        for aspect in ALL_ASPECTS:
            cell = cells[aspect]
            breakdown.append(cell)
            if aspect in active:
                total += weights[aspect] * cell.avg_signed_score
        scored.append(
            InsurerScore(
                insurer=insurer,
                total_score=total,
                aspect_breakdown=tuple(breakdown),
            )
        )

    scored.sort(key=lambda item: item.total_score, reverse=True)
    return RecommendationResult(
        persona_name=persona_name,
        weights=base_weights,
        rankings=tuple(scored),
    )


def rank_insurers(
    raw_weights: dict[CanonicalAspect, float],
    *,
    persona_name: str = "custom",
    aggregate_csv: Path | None = None,
) -> RecommendationResult:
    weights = normalize_weights(raw_weights)
    matrix = load_insurer_aspect_matrix(aggregate_csv)

    scored: list[InsurerScore] = []
    for insurer, cells in matrix.items():
        breakdown: list[AspectCell] = []
        total = 0.0
        for aspect in ALL_ASPECTS:
            cell = cells[aspect]
            breakdown.append(cell)
            total += weights[aspect] * cell.avg_signed_score
        scored.append(
            InsurerScore(
                insurer=insurer,
                total_score=total,
                aspect_breakdown=tuple(breakdown),
            )
        )

    scored.sort(key=lambda item: item.total_score, reverse=True)
    return RecommendationResult(
        persona_name=persona_name,
        weights=weights,
        rankings=tuple(scored),
    )


def aspect_label(aspect: CanonicalAspect) -> str:
    return CANONICAL_ASPECT_LABELS[aspect]


def collect_sparse_warnings(
    weights: dict[CanonicalAspect, float],
    rankings: tuple[InsurerScore, ...],
    *,
    top_n: int = DEFAULT_TOP_N,
    sparse_max_n: int = SPARSE_MAX_N,
    weight_threshold: float = SPARSE_WEIGHT_WARNING_THRESHOLD,
) -> tuple[RecommendationWarning, ...]:
    """Warn when a high-priority aspect for a top insurer has very few review snippets."""
    warnings: list[RecommendationWarning] = []
    for item in rankings[:top_n]:
        for cell in item.aspect_breakdown:
            w = weights[cell.aspect]
            if w < weight_threshold:
                continue
            if cell.evidence_count > sparse_max_n:
                continue
            warnings.append(
                RecommendationWarning(
                    insurer=item.insurer,
                    aspect=cell.aspect,
                    aspect_label=cell.aspect_label,
                    review_score=cell.avg_signed_score,
                    evidence_count=cell.evidence_count,
                    normalized_weight=w,
                    message=(
                        f"{cell.aspect_label}: {CUSTOMER_REPORTED_LABEL} based on only "
                        f"{cell.evidence_count} review snippet(s) "
                        f"(weight {w:.2f}) — interpret cautiously"
                    ),
                )
            )
    return tuple(warnings)


def recommend_insurers(
    raw_weights: dict[CanonicalAspect, float],
    *,
    persona_name: str = "custom",
    aggregate_csv: Path | None = None,
    top_n: int = DEFAULT_TOP_N,
) -> InsurerRecommendation:
    """
    Rank insurers and return top-N with sparse-evidence warnings.

    Ranking formula is unchanged from rank_insurers(); warnings do not alter scores.
    """
    result = rank_insurers(
        raw_weights,
        persona_name=persona_name,
        aggregate_csv=aggregate_csv,
    )
    warnings = collect_sparse_warnings(result.weights, result.rankings, top_n=top_n)
    return InsurerRecommendation(
        persona_name=result.persona_name,
        weights=result.weights,
        top3=result.rankings[:top_n],
        warnings=warnings,
        rankings=result.rankings,
    )
