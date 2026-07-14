#!/usr/bin/env python3
"""Audit top-3 recommendations across persona grid (Phase 1 engine)."""

from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.services.hybrid_recommender import FIT_TIE_BAND, recommend_policies
from scripts.audit_persona_tiebreak import PERSONAS, Persona, aspect_weights

OUTPUT = ROOT / "data" / "validation" / "persona_top3_audit.json"


def _fmt_rank(rec) -> dict:
    return {
        "policy_id": rec.policy.policy_id,
        "policy_name": rec.policy.policy_name,
        "insurer": rec.policy.insurer,
        "policy_fit": round(rec.policy_fit, 4),
        "premium_indicative_annual": rec.policy.premium_indicative_annual,
    }


def audit_top3(persona: Persona) -> dict:
    result = recommend_policies(
        age=persona.age,
        cover_wanted=persona.cover_wanted,
        budget_annual=persona.budget_annual,
        budget_strict=persona.budget_strict,
        experience_weights=persona.experience_weights,
        persona_name=persona.name,
        top_n=3,
    )
    top3 = [_fmt_rank(r) for r in result.top[:3]]
    while len(top3) < 3:
        top3.append(None)
    return {
        "persona": persona.name,
        "description": persona.description,
        "age": persona.age,
        "cover_wanted": persona.cover_wanted,
        "eligible_count": len(result.rankings),
        "excluded_count": len(result.excluded),
        "first": top3[0],
        "second": top3[1],
        "third": top3[2],
    }


def main() -> int:
    rows = [audit_top3(p) for p in PERSONAS]

    print("=== TOP-3 AUDIT (20 personas, v2 Phase 1a+b+c) ===\n")
    print(f"FIT_TIE_BAND = {FIT_TIE_BAND}\n")
    header = (
        f"{'Persona':<26} {'#1':<28} {'fit':<6} "
        f"{'#2':<28} {'fit':<6} {'#3':<28} {'fit':<6}"
    )
    print(header)
    print("-" * len(header))

    for row in rows:
        def cell(slot: dict | None, field: str) -> str:
            if not slot:
                return "—"
            return str(slot[field])[:26]

        def fit(slot: dict | None) -> str:
            if not slot:
                return "—"
            return f"{slot['policy_fit']:.3f}"

        print(
            f"{row['persona']:<26} "
            f"{cell(row['first'], 'policy_name'):<28} {fit(row['first']):<6} "
            f"{cell(row['second'], 'policy_name'):<28} {fit(row['second']):<6} "
            f"{cell(row['third'], 'policy_name'):<28} {fit(row['third']):<6}"
        )

    first_counts = Counter(r["first"]["policy_id"] for r in rows if r["first"])
    second_counts = Counter(r["second"]["policy_id"] for r in rows if r["second"])
    third_counts = Counter(r["third"]["policy_id"] for r in rows if r["third"])

    print("\n=== PODIUM FREQUENCY ===")
    print("#1 by policy:")
    for pid, n in first_counts.most_common():
        name = next(r["first"]["policy_name"] for r in rows if r["first"]["policy_id"] == pid)
        print(f"  {name} ({pid}): {n}/20")

    print("\n#2 by policy (top 5):")
    for pid, n in second_counts.most_common(5):
        name = next(r["second"]["policy_name"] for r in rows if r["second"]["policy_id"] == pid)
        print(f"  {name}: {n}/20")

    print("\n#3 by policy (top 5):")
    for pid, n in third_counts.most_common(5):
        name = next(r["third"]["policy_name"] for r in rows if r["third"]["policy_id"] == pid)
        print(f"  {name}: {n}/20")

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(
        json.dumps(
            {
                "schema_version": "persona_top3_audit_v1",
                "fit_tie_band": FIT_TIE_BAND,
                "persona_count": len(rows),
                "first_place_counts": dict(first_counts),
                "personas": rows,
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    print(f"\nWrote {OUTPUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
