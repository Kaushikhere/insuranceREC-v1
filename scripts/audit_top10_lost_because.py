#!/usr/bin/env python3
"""Top-10 audit with per-policy 'lost because' diagnosis (mentor debug)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.services.hybrid_recommender import FIT_TIE_BAND, recommend_policies
from app.services.policy_eligibility import filter_policies, load_policies
from app.services.policy_fit_scorer import score_policy_fit
from app.services.why_not import diagnose_lost_because


REFERENCE_PERSONA = {"age": 28, "cover_wanted": 1_000_000, "name": "young_28_10l"}


def top10_table(age: int, cover_wanted: int, persona_name: str) -> list[dict]:
    result = recommend_policies(
        age=age, cover_wanted=cover_wanted, persona_name=persona_name, top_n=10
    )
    ordered = list(result.rankings[:10])

    rows: list[dict] = []
    for rank_idx, fit_res in enumerate(ordered):
        why = diagnose_lost_because(ordered, rank_idx)
        rows.append(
            {
                "rank": rank_idx + 1,
                "policy_id": fit_res.policy.policy_id,
                "policy_name": fit_res.policy.policy_name,
                "insurer": fit_res.policy.insurer,
                "policy_fit": round(fit_res.policy_fit, 4),
                "premium_indicative_annual": fit_res.policy.premium_indicative_annual,
                "restoration_benefit": fit_res.policy.restoration_benefit,
                "room_rent_limit": fit_res.policy.room_rent_limit,
                "ncb_available": fit_res.policy.ncb_available,
                "opd_cover": fit_res.policy.opd_cover,
                "wellness_benefit": fit_res.policy.wellness_benefit,
                "lost_because": why.lost_because,
                "lost_because_label": why.lost_because_label,
                "similar_brochure_to": why.similar_brochure_to,
                "is_duplicate_profile": why.is_duplicate_profile,
                "feature_breakdown": [
                    {
                        "feature": fs.feature.value,
                        "label": fs.feature_label,
                        "score": fs.score,
                        "weight": round(fs.weight, 4),
                    }
                    for fs in fit_res.feature_breakdown
                    if fs.known
                ],
            }
        )
    return rows


def compare_policies(policy_ids: list[str], age: int, cover_wanted: int) -> list[dict]:
    policies = load_policies()
    by_id = {p.policy_id: p for p in policies}
    eligible = filter_policies(policies, age=age, cover_wanted=cover_wanted)
    elig_by_id = {r.policy.policy_id: r for r in eligible if r.eligible}

    out = []
    for pid in policy_ids:
        if pid not in elig_by_id:
            out.append({"policy_id": pid, "error": "not eligible"})
            continue
        scored = score_policy_fit(elig_by_id[pid], cover_wanted=cover_wanted)
        p = by_id[pid]
        out.append(
            {
                "policy_id": pid,
                "policy_name": p.policy_name,
                "policy_fit": round(scored.policy_fit, 4),
                "premium": p.premium_indicative_annual,
                "co_pay_pct": p.co_pay_pct,
                "room_rent_limit": p.room_rent_limit,
                "restoration_benefit": p.restoration_benefit,
                "ped_waiting_years": p.ped_waiting_years,
                "named_ailment_waiting_years": p.named_ailment_waiting_years,
                "ncb_available": p.ncb_available,
                "opd_cover": p.opd_cover,
                "daycare_cover": p.daycare_cover,
                "wellness_benefit": p.wellness_benefit,
                "health_checkup": p.health_checkup,
                "features": {
                    fs.feature.value: round(fs.score, 4) if fs.score is not None else None
                    for fs in scored.feature_breakdown
                    if fs.known
                },
            }
        )
    return out


def main() -> int:
    age = REFERENCE_PERSONA["age"]
    cover = REFERENCE_PERSONA["cover_wanted"]

    flagship_ids = [
        "care_supreme",
        "care_ultimate_care",
        "icici_elevate",
        "hdfc_optima_secure_plus",
        "niva_reassure_2_platinum_plus",
        "star_super_star",
    ]
    comparison = compare_policies(flagship_ids, age, cover)
    top10 = top10_table(age, cover, REFERENCE_PERSONA["name"])

    print("=== FLAGSHIP FEATURE COMPARISON (age 28, Rs 10L) ===\n")
    for row in comparison:
        if "error" in row:
            print(f"{row['policy_id']}: {row['error']}")
            continue
        print(f"{row['policy_name']} ({row['policy_id']})")
        print(f"  fit={row['policy_fit']} premium=Rs {row['premium']:,}")
        print(
            f"  CSV: restore={row['restoration_benefit']} room={row['room_rent_limit']} "
            f"ncb={row['ncb_available']} opd={row['opd_cover']} wellness={row['wellness_benefit']}"
        )
        print(f"  feature scores: {row['features']}")
        print()

    print("=== TOP 10 + LOST BECAUSE (age 28, Rs 10L) ===\n")
    print(f"{'#':<3} {'Policy':<32} {'Fit':<6} {'Premium':<8} Lost because")
    print("-" * 110)
    for row in top10:
        prem = row["premium_indicative_annual"]
        prem_s = f"Rs {prem:,}" if prem else "-"
        print(
            f"{row['rank']:<3} {row['policy_name'][:31]:<32} {row['policy_fit']:<6} "
            f"{prem_s:<8} {row['lost_because']}"
        )

    out_path = ROOT / "data" / "validation" / "top10_lost_because_audit.json"
    out_path.write_text(
        json.dumps(
            {
                "persona": REFERENCE_PERSONA,
                "fit_tie_band": FIT_TIE_BAND,
                "flagship_comparison": comparison,
                "top10": top10,
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    print(f"\nWrote {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
