#!/usr/bin/env python3
"""
Audit: does policy fit, premium, or experience decide the #1 recommendation?

Runs N diverse personas and compares:
  - Fit-only winner (brochure rank before hierarchical reorder)
  - Final winner (after premium + sparse-aware experience on exact ties)

Run:
    python scripts/audit_persona_tiebreak.py
    python scripts/audit_persona_tiebreak.py --json
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.constants.canonical_aspects import CanonicalAspect
from app.services.hybrid_recommender import (
    FIT_TIE_BAND,
    apply_hierarchical_rank,
    default_experience_weights,
    recommend_policies,
)
from app.services.insurer_recommender import load_insurer_aspect_matrix
from app.services.policy_eligibility import filter_policies, load_policies
from app.services.policy_fit_scorer import rank_policies_by_fit

OUTPUT_JSON = ROOT / "data" / "validation" / "persona_tiebreak_audit.json"


@dataclass(frozen=True)
class Persona:
    name: str
    age: int
    cover_wanted: int
    description: str
    experience_weights: dict[CanonicalAspect, float] | None = None
    budget_annual: int | None = None
    budget_strict: bool = False


def balanced_weights() -> dict[CanonicalAspect, float]:
    return default_experience_weights()


def aspect_weights(**overrides: float) -> dict[CanonicalAspect, float]:
    weights = balanced_weights()
    for key, value in overrides.items():
        weights[CanonicalAspect(key)] = float(value)
    return weights


PERSONAS: tuple[Persona, ...] = (
    Persona("young_25_10l", 25, 1_000_000, "25yo, ₹10L cover, balanced"),
    Persona("young_28_10l", 28, 1_000_000, "28yo, ₹10L cover, balanced"),
    Persona("young_30_5l", 30, 500_000, "30yo, ₹5L cover, balanced"),
    Persona("young_28_12l", 28, 1_200_000, "28yo, ₹12L cover, balanced"),
    Persona("young_33_20l", 33, 2_000_000, "33yo, ₹20L cover, balanced"),
    Persona("high_cover_28_50l", 28, 5_000_000, "28yo, ₹50L cover, balanced"),
    Persona("mid_40_10l", 40, 1_000_000, "40yo, ₹10L cover, balanced"),
    Persona("mid_45_20l", 45, 2_000_000, "45yo, ₹20L cover, balanced"),
    Persona("mid_50_25l", 50, 2_500_000, "50yo, ₹25L cover, balanced"),
    Persona("family_32_15l", 32, 1_500_000, "32yo parent, ₹15L cover"),
    Persona("low_cover_45_5l", 45, 500_000, "45yo, ₹5L cover"),
    Persona("senior_58_10l", 58, 1_000_000, "58yo, ₹10L cover"),
    Persona("senior_62_10l", 62, 1_000_000, "62yo, ₹10L cover (HDFC/Young Star out)"),
    Persona("senior_55_15l", 55, 1_500_000, "55yo, ₹15L cover"),
    Persona("claims_heavy_28_12l", 28, 1_200_000, "Claims-focused user", aspect_weights(claims=5)),
    Persona("hospital_heavy_28_10l", 28, 1_000_000, "Hospital network focus", aspect_weights(hospital_network=5)),
    Persona("app_heavy_32_10l", 32, 1_000_000, "App experience focus", aspect_weights(app_experience=5)),
    Persona("pricing_heavy_35_10l", 35, 1_000_000, "Price/value focus", aspect_weights(pricing_value=5)),
    Persona("support_heavy_28_10l", 28, 1_000_000, "Customer support focus", aspect_weights(customer_support=5)),
    Persona("transparency_heavy_40_10l", 40, 1_000_000, "Transparency focus", aspect_weights(transparency=5)),
)


def audit_persona(persona: Persona) -> dict:
    policies = load_policies()
    matrix = load_insurer_aspect_matrix()
    exp_weights = persona.experience_weights or balanced_weights()

    eligibility = filter_policies(
        policies,
        age=persona.age,
        cover_wanted=persona.cover_wanted,
        budget_annual=persona.budget_annual,
        budget_strict=persona.budget_strict,
    )
    eligible = tuple(r for r in eligibility if r.eligible)

    if not eligible:
        return {
            "persona": persona.name,
            "description": persona.description,
            "age": persona.age,
            "cover_wanted": persona.cover_wanted,
            "eligible_count": 0,
            "fit_winner": None,
            "final_winner": None,
            "hierarchical_changed_winner": False,
            "tie_break_applied": False,
            "verdict": "no_eligible",
        }

    fit_ranked = rank_policies_by_fit(
        eligible,
        cover_wanted=persona.cover_wanted,
        budget_annual=persona.budget_annual,
    )
    fit_top = fit_ranked[0]

    ordered, experience_by_id, tie_break_applied, _confidence = apply_hierarchical_rank(
        fit_ranked,
        exp_weights,
        matrix,
        fit_tie_band=FIT_TIE_BAND,
    )
    final_top = ordered[0]

    hierarchical_changed = fit_top.policy.policy_id != final_top.policy.policy_id

    api_result = recommend_policies(
        age=persona.age,
        cover_wanted=persona.cover_wanted,
        budget_annual=persona.budget_annual,
        budget_strict=persona.budget_strict,
        experience_weights=exp_weights,
        persona_name=persona.name,
    )
    api_top = api_result.top[0] if api_result.top else None

    return {
        "persona": persona.name,
        "description": persona.description,
        "age": persona.age,
        "cover_wanted": persona.cover_wanted,
        "eligible_count": len(eligible),
        "fit_winner": {
            "policy_id": fit_top.policy.policy_id,
            "policy_name": fit_top.policy.policy_name,
            "insurer": fit_top.policy.insurer,
            "policy_fit": round(fit_top.policy_fit, 4),
            "premium_indicative_annual": fit_top.policy.premium_indicative_annual,
        },
        "final_winner": {
            "policy_id": final_top.policy.policy_id,
            "policy_name": final_top.policy.policy_name,
            "insurer": final_top.policy.insurer,
            "policy_fit": round(final_top.policy_fit, 4),
            "premium_indicative_annual": final_top.policy.premium_indicative_annual,
            "experience_score": experience_by_id.get(final_top.policy.policy_id),
        },
        "hierarchical_changed_winner": hierarchical_changed,
        "experience_changed_winner": hierarchical_changed,
        "tie_break_applied": tie_break_applied,
        "api_matches": api_top.policy.policy_id == final_top.policy.policy_id if api_top else False,
        "verdict": "hierarchical_decided" if hierarchical_changed else "policy_fit_decided",
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Audit policy-fit vs hierarchical rank (premium + experience) influence."
    )
    parser.add_argument("--json", action="store_true", help="Write JSON report to data/validation/")
    args = parser.parse_args()

    results = [audit_persona(p) for p in PERSONAS]

    eligible_rows = [r for r in results if r["verdict"] != "no_eligible"]
    fit_wins = sum(1 for r in eligible_rows if not r["hierarchical_changed_winner"])
    hierarchical_wins = sum(1 for r in eligible_rows if r["hierarchical_changed_winner"])
    tie_break_count = sum(1 for r in eligible_rows if r["tie_break_applied"])
    total = len(eligible_rows)

    print("=== PERSONA HIERARCHICAL RANK AUDIT (20 personas) ===\n")
    print(f"FIT_TIE_BAND = {FIT_TIE_BAND} (premium in band; experience on exact fit ties)\n")
    print(f"Eligible personas: {total}/{len(results)}\n")
    print(f"{'Persona':<28} {'Fit winner':<32} {'Final #1':<32} {'Changed?':<8}")
    print("-" * 104)
    for row in results:
        if row["verdict"] == "no_eligible":
            print(f"{row['persona']:<28} {'(no eligible policies)':<32}")
            continue
        fit = row["fit_winner"]
        final = row["final_winner"]
        changed = "YES" if row["hierarchical_changed_winner"] else "no"
        print(
            f"{row['persona']:<28} "
            f"{fit['policy_name'][:30]:<32} "
            f"{final['policy_name'][:30]:<32} "
            f"{changed:<8}"
        )

    print("\n=== SUMMARY ===")
    print(f"Policy fit decided #1:        {fit_wins}/{total} ({100 * fit_wins / total:.0f}%)")
    print(f"Hierarchical changed #1:      {hierarchical_wins}/{total} ({100 * hierarchical_wins / total:.0f}%)")
    print(f"Experience tie-break in band: {tie_break_count}/{total}")

    if hierarchical_wins <= 2:
        print("\nVERDICT: SAFE — premium/experience reorder rarely flips #1. MVP defensible.")
        exit_code = 0
    elif hierarchical_wins <= total * 0.25:
        print("\nVERDICT: ACCEPTABLE — hierarchical reorder flips occasionally; brochure fit still primary.")
        exit_code = 0
    else:
        print("\nVERDICT: REVIEW NEEDED — hierarchical reorder changes winner too often.")
        print("         Do NOT rebalance corpus yet — discuss architecture first.")
        exit_code = 1

    if args.json:
        OUTPUT_JSON.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "schema_version": "persona_tiebreak_audit_v2",
            "fit_tie_band": FIT_TIE_BAND,
            "ranking_mode": "hierarchical_premium_then_experience_exact_ties",
            "persona_count": len(PERSONAS),
            "eligible_count": total,
            "policy_fit_decided": fit_wins,
            "hierarchical_changed_winner": hierarchical_wins,
            "experience_changed_winner": hierarchical_wins,
            "tie_break_applied_count": tie_break_count,
            "personas": results,
        }
        OUTPUT_JSON.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        print(f"\nWrote {OUTPUT_JSON}")

    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
