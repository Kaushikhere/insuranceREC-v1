"""
Day 1 — demonstrate frozen insurer recommender with sparse warnings.

Usage:
    python scripts/run_insurer_recommendation_day1.py
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.constants.canonical_aspects import CanonicalAspect
from app.services.insurer_recommender import (
    CUSTOMER_REPORTED_LABEL,
    evidence_strength,
    recommend_insurers,
)

A = CanonicalAspect

PERSONAS: dict[str, dict[CanonicalAspect, float]] = {
    "P4_hospital_heavy": {a: (5 if a == A.HOSPITAL_NETWORK else 1) for a in CanonicalAspect},
    "P7_balanced": {a: 1 for a in CanonicalAspect},
}


def _print_recommendation(result) -> None:
    print(f"\n{'=' * 72}")
    print(f"PERSONA: {result.persona_name}")
    print(f"Signal type: {CUSTOMER_REPORTED_LABEL}\n")
    print("Top 3 insurers:")
    for rank, item in enumerate(result.top3, start=1):
        print(f"  #{rank} {item.insurer}  (R_i = {item.total_score:+.4f})")
        drivers = sorted(
            item.aspect_breakdown,
            key=lambda c: abs(result.weights[c.aspect] * c.avg_signed_score),
            reverse=True,
        )[:3]
        for cell in drivers:
            strength = evidence_strength(cell.evidence_count)
            print(
                f"       {cell.aspect_label}: {cell.avg_signed_score:+.4f}  "
                f"n={cell.evidence_count}  [{strength}]"
            )

    if result.warnings:
        print("\nWarnings (ranking unchanged):")
        for w in result.warnings:
            print(f"  [{w.insurer}] {w.message}")
    else:
        print("\nWarnings: none")


def main() -> None:
    print("Day 1 — Frozen Insurer Recommender (warnings only, no formula change)")
    for name, weights in PERSONAS.items():
        _print_recommendation(recommend_insurers(weights, persona_name=name))


if __name__ == "__main__":
    main()
