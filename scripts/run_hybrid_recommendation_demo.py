"""Day 5 demo — hybrid policy recommendation for sample personas."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.constants.canonical_aspects import CanonicalAspect
from app.services.hybrid_recommender import recommend_policies


def _print_result(result) -> None:
    print(f"\n{'=' * 60}")
    print(f"Persona: {result.persona_name}")
    print(
        f"age={result.age}  cover_wanted=Rs.{result.cover_wanted:,}  "
        f"budget={result.budget_annual}  strict={result.budget_strict}"
    )
    print(f"FIT_TIE_BAND={result.fit_tie_band}")
    print("-" * 60)

    if result.excluded:
        print("Excluded:")
        for ex in result.excluded:
            print(f"  - {ex.policy.policy_name} ({ex.policy.insurer}): {ex.excluded_reason}")

    print("\nTop recommendations:")
    for item in result.top:
        print(
            f"\n  #{item.rank} {item.policy.policy_name} — {item.policy.insurer}"
        )
        print(
            f"      policy_fit={item.policy_fit:.3f}  completeness={item.completeness:.0%}  "
            f"selected_cover=Rs.{item.selected_cover:,}  budget={item.budget_status}"
        )
        print(
            f"      experience_score={item.experience_score}  "
            f"scope={item.experience_scope}  confidence={item.ranking_confidence}  "
            f"tie_break={item.tie_break_applied}"
        )
        print("      Reasons:")
        for reason in item.reasons:
            safe = reason.replace("₹", "Rs.").replace("≥", ">=")
            print(f"        - {safe}")
        print("      Warnings:")
        for warning in item.warnings:
            safe = warning.replace("≤", "<=").replace("—", "-")
            print(f"        ! {safe}")


def main() -> int:
    personas = [
        dict(
            persona_name="young_10l_balanced",
            age=35,
            cover_wanted=1_000_000,
            budget_annual=30_000,
        ),
        dict(
            persona_name="senior_62",
            age=62,
            cover_wanted=1_000_000,
        ),
        dict(
            persona_name="hospital_heavy",
            age=35,
            cover_wanted=1_500_000,
            experience_weights={
                a: (5.0 if a == CanonicalAspect.HOSPITAL_NETWORK else 1.0)
                for a in CanonicalAspect
            },
        ),
        dict(
            persona_name="claims_heavy",
            age=28,
            cover_wanted=1_200_000,
            experience_weights={
                a: (5.0 if a == CanonicalAspect.CLAIMS else 1.0)
                for a in CanonicalAspect
            },
        ),
    ]

    for kwargs in personas:
        result = recommend_policies(**kwargs)
        _print_result(result)

    print(f"\n{'=' * 60}")
    print("Day 5 hybrid demo complete.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
