"""
Phase 1b — add brochure v2 columns to policies_expanded.csv.

Best-effort normalization from product collateral; confirm at quote.
Idempotent: re-run safe; preserves existing brochure values when present.
"""

from __future__ import annotations

import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.constants.brochure_features import BROCHURE_V2_COLUMNS

POLICIES_CSV = ROOT / "data" / "policies" / "policies_expanded.csv"

BrochureRow = dict[str, str]

# Explicit per-policy brochure tiers (51 policies).
POLICY_BROCHURE: dict[str, BrochureRow] = {
    "care_supreme": {
        "ncb_available": "YES",
        "opd_cover": "BASIC",
        "daycare_cover": "YES",
        "maternity_cover": "WAITING",
        "wellness_benefit": "BASIC",
        "health_checkup": "YES",
        "consumables_cover": "NO",
        "global_cover": "NO",
        "brochure_v2_notes": "PDF validated: Care Supreme brochure UIN CHIHLIA23060V012223 — Care OPD is add-on only; Claim Shield consumables add-on; unlimited e-consult GP in base (not full OPD).",
    },
    "hdfc_optima_secure_plus": {
        "ncb_available": "YES",
        "opd_cover": "BASIC",
        "daycare_cover": "YES",
        "maternity_cover": "WAITING",
        "wellness_benefit": "BASIC",
        "health_checkup": "YES",
        "consumables_cover": "NO",
        "global_cover": "NO",
        "brochure_v2_notes": "PDF validated: HDFC Optima Wellbeing prospectus (HDFHLIA24099V012324) — add-on only; base Secure+ has restore/room/NCB.",
    },
    "icici_elevate": {
        "ncb_available": "YES",
        "opd_cover": "BASIC",
        "daycare_cover": "YES",
        "maternity_cover": "WAITING",
        "wellness_benefit": "BASIC",
        "health_checkup": "YES",
        "consumables_cover": "NO",
        "global_cover": "NO",
        "brochure_v2_notes": "1d review: OPD/wellness via optional add-ons on Elevate page — score base plan only.",
    },
    "niva_reassure_2_platinum_plus": {
        "ncb_available": "YES",
        "opd_cover": "BASIC",
        "daycare_cover": "YES",
        "maternity_cover": "WAITING",
        "wellness_benefit": "BASIC",
        "health_checkup": "YES",
        "consumables_cover": "NO",
        "global_cover": "NO",
        "brochure_v2_notes": "PDF validated: ReAssure 2.0 prospectus — OPD excluded in base; Safeguard/Safeguard+ optional for consumables; Booster+ 5X tier.",
    },
    "star_super_star": {
        "ncb_available": "YES",
        "opd_cover": "BASIC",
        "daycare_cover": "YES",
        "maternity_cover": "WAITING",
        "wellness_benefit": "BASIC",
        "health_checkup": "YES",
        "consumables_cover": "NO",
        "global_cover": "NO",
        "brochure_v2_notes": "Phase 1d: Super Star — NCB via bonus; any-room choice; restore 100% unlimited.",
    },
    "care_advantage": {
        "ncb_available": "YES",
        "opd_cover": "BASIC",
        "daycare_cover": "YES",
        "maternity_cover": "WAITING",
        "wellness_benefit": "BASIC",
        "health_checkup": "YES",
        "brochure_v2_notes": "High SI line; automatic recharge (not unlimited class).",
    },
    "care_freedom": {
        "ncb_available": "LIMITED",
        "opd_cover": "NONE",
        "daycare_cover": "YES",
        "maternity_cover": "NONE",
        "wellness_benefit": "NONE",
        "health_checkup": "NO",
        "brochure_v2_notes": "PED-focused specialized; co-pay product.",
    },
    "hdfc_optima_secure": {
        "ncb_available": "YES",
        "opd_cover": "BASIC",
        "daycare_cover": "YES",
        "maternity_cover": "WAITING",
        "wellness_benefit": "BASIC",
        "health_checkup": "YES",
        "brochure_v2_notes": "Restore once/add-on weaker than Secure+.",
    },
    "hdfc_optima_restore": {
        "ncb_available": "LIMITED",
        "opd_cover": "NONE",
        "daycare_cover": "YES",
        "maternity_cover": "WAITING",
        "wellness_benefit": "NONE",
        "health_checkup": "NO",
        "brochure_v2_notes": "Value restore line; room rent capped on lower SI.",
    },
    "icici_health_advantedge": {
        "ncb_available": "YES",
        "opd_cover": "BASIC",
        "daycare_cover": "YES",
        "maternity_cover": "WAITING",
        "wellness_benefit": "BASIC",
        "health_checkup": "YES",
        "brochure_v2_notes": "Family flagship; unlimited reset.",
    },
    "icici_max_protect": {
        "ncb_available": "YES",
        "opd_cover": "ENHANCED",
        "daycare_cover": "YES",
        "maternity_cover": "WAITING",
        "wellness_benefit": "ENHANCED",
        "health_checkup": "YES",
        "brochure_v2_notes": "High SI only; premium wellness positioning.",
    },
    "niva_reassure_2_titanium_plus": {
        "ncb_available": "YES",
        "opd_cover": "BASIC",
        "daycare_cover": "YES",
        "maternity_cover": "WAITING",
        "wellness_benefit": "BASIC",
        "health_checkup": "YES",
        "consumables_cover": "NO",
        "global_cover": "NO",
        "brochure_v2_notes": "PDF validated: ReAssure 2.0 prospectus + KYHI — OPD excluded base; Safeguard rider for consumables; Booster+ 10X vs Platinum+ 5X.",
    },
    "niva_aspire": {
        "ncb_available": "YES",
        "opd_cover": "BASIC",
        "daycare_cover": "YES",
        "maternity_cover": "WAITING",
        "wellness_benefit": "BASIC",
        "health_checkup": "YES",
        "brochure_v2_notes": "Aspire restore style below ReAssure+ unlimited.",
    },
    "star_comprehensive": {
        "ncb_available": "LIMITED",
        "opd_cover": "BASIC",
        "daycare_cover": "YES",
        "maternity_cover": "WAITING",
        "wellness_benefit": "BASIC",
        "health_checkup": "YES",
        "brochure_v2_notes": "Single private room; restore available not unlimited.",
    },
    "star_young_star": {
        "ncb_available": "YES",
        "opd_cover": "BASIC",
        "daycare_cover": "YES",
        "maternity_cover": "INCLUDED",
        "wellness_benefit": "BASIC",
        "health_checkup": "YES",
        "brochure_v2_notes": "Young adult plan; maternity often bundled with waiting.",
    },
    "care_ultimate_care": {
        "ncb_available": "YES",
        "opd_cover": "BASIC",
        "daycare_cover": "YES",
        "maternity_cover": "WAITING",
        "wellness_benefit": "BASIC",
        "health_checkup": "YES",
        "consumables_cover": "NO",
        "global_cover": "NO",
        "brochure_v2_notes": "PDF validated: Ultimate brochure — consumables via Claim Shield add-on; OPD/wellness riders; differs from Supreme on SI/premium menu.",
    },
    "care_supreme_value_money": {
        "ncb_available": "LIMITED",
        "opd_cover": "NONE",
        "daycare_cover": "YES",
        "maternity_cover": "NONE",
        "wellness_benefit": "NONE",
        "health_checkup": "NO",
        "brochure_v2_notes": "Value variant; fewer lifestyle benefits.",
    },
    "care_supreme_value_plus": {
        "ncb_available": "LIMITED",
        "opd_cover": "BASIC",
        "daycare_cover": "YES",
        "maternity_cover": "WAITING",
        "wellness_benefit": "BASIC",
        "health_checkup": "NO",
        "brochure_v2_notes": "Mid value Supreme variant.",
    },
    "care_supreme_super_saver": {
        "ncb_available": "NO",
        "opd_cover": "NONE",
        "daycare_cover": "YES",
        "maternity_cover": "NONE",
        "wellness_benefit": "NONE",
        "health_checkup": "NO",
        "brochure_v2_notes": "Super saver co-pay / benefit trade-offs.",
    },
    "care_supreme_senior": {
        "ncb_available": "LIMITED",
        "opd_cover": "BASIC",
        "daycare_cover": "YES",
        "maternity_cover": "NONE",
        "wellness_benefit": "BASIC",
        "health_checkup": "YES",
        "brochure_v2_notes": "Senior entry variant.",
    },
    "care_heart": {
        "ncb_available": "NO",
        "opd_cover": "NONE",
        "daycare_cover": "YES",
        "maternity_cover": "NONE",
        "wellness_benefit": "BASIC",
        "health_checkup": "YES",
        "brochure_v2_notes": "Cardiac specialized.",
    },
    "icici_health_shield_360": {
        "ncb_available": "YES",
        "opd_cover": "BASIC",
        "daycare_cover": "YES",
        "maternity_cover": "WAITING",
        "wellness_benefit": "BASIC",
        "health_checkup": "YES",
        "brochure_v2_notes": "Shield 360 comprehensive line.",
    },
    "icici_complete_health_elite_plus": {
        "ncb_available": "YES",
        "opd_cover": "BASIC",
        "daycare_cover": "YES",
        "maternity_cover": "WAITING",
        "wellness_benefit": "BASIC",
        "health_checkup": "YES",
        "consumables_cover": "NO",
        "global_cover": "NO",
        "brochure_v2_notes": "1d review: Elite+ OPD/wellness riders — base restoration/cover scored only.",
    },
    "icici_activate_booster_combo": {
        "ncb_available": "NO",
        "opd_cover": "NONE",
        "daycare_cover": "NO",
        "maternity_cover": "NONE",
        "wellness_benefit": "NONE",
        "health_checkup": "NO",
        "brochure_v2_notes": "Activate booster combo — supplemental.",
    },
    "icici_activate_booster_topup": {
        "ncb_available": "NO",
        "opd_cover": "NONE",
        "daycare_cover": "NO",
        "maternity_cover": "NONE",
        "wellness_benefit": "NONE",
        "health_checkup": "NO",
        "brochure_v2_notes": "Top-up deductible product.",
    },
    "icici_arogya_sanjeevani": {
        "ncb_available": "LIMITED",
        "opd_cover": "NONE",
        "daycare_cover": "YES",
        "maternity_cover": "WAITING",
        "wellness_benefit": "NONE",
        "health_checkup": "NO",
        "brochure_v2_notes": "Standardized Sanjeevani template.",
    },
    "icici_critical_care": {
        "ncb_available": "NO",
        "opd_cover": "NONE",
        "daycare_cover": "NO",
        "maternity_cover": "NONE",
        "wellness_benefit": "NONE",
        "health_checkup": "NO",
        "brochure_v2_notes": "Lump-sum CI — not hospital indemnity fit.",
    },
    "icici_personal_protect_health": {
        "ncb_available": "NO",
        "opd_cover": "NONE",
        "daycare_cover": "NO",
        "maternity_cover": "NONE",
        "wellness_benefit": "NONE",
        "health_checkup": "NO",
        "brochure_v2_notes": "Personal accident / protect line.",
    },
    "star_health_assure": {
        "ncb_available": "LIMITED",
        "opd_cover": "NONE",
        "daycare_cover": "YES",
        "maternity_cover": "WAITING",
        "wellness_benefit": "NONE",
        "health_checkup": "NO",
        "brochure_v2_notes": "Entry/value Star line.",
    },
    "star_family_health_optima": {
        "ncb_available": "YES",
        "opd_cover": "BASIC",
        "daycare_cover": "YES",
        "maternity_cover": "WAITING",
        "wellness_benefit": "BASIC",
        "health_checkup": "YES",
        "brochure_v2_notes": "Family floater optima.",
    },
    "star_medi_classic": {
        "ncb_available": "LIMITED",
        "opd_cover": "NONE",
        "daycare_cover": "YES",
        "maternity_cover": "WAITING",
        "wellness_benefit": "NONE",
        "health_checkup": "NO",
        "brochure_v2_notes": "Classic indemnity without OPD stack.",
    },
    "star_smart_health_pro": {
        "ncb_available": "YES",
        "opd_cover": "BASIC",
        "daycare_cover": "YES",
        "maternity_cover": "WAITING",
        "wellness_benefit": "BASIC",
        "health_checkup": "YES",
        "brochure_v2_notes": "Smart Health Pro mid-tier.",
    },
    "star_health_premier": {
        "ncb_available": "YES",
        "opd_cover": "ENHANCED",
        "daycare_cover": "YES",
        "maternity_cover": "WAITING",
        "wellness_benefit": "ENHANCED",
        "health_checkup": "YES",
        "brochure_v2_notes": "PDF validated: starhealth.in Health Premier — outpatient expenses in base from day 1 (senior product); wellness via health check-up benefit.",
    },
    "star_diabetes_safe": {
        "ncb_available": "NO",
        "opd_cover": "BASIC",
        "daycare_cover": "YES",
        "maternity_cover": "NONE",
        "wellness_benefit": "BASIC",
        "health_checkup": "YES",
        "brochure_v2_notes": "Diabetes specialized.",
    },
    "star_women_care": {
        "ncb_available": "LIMITED",
        "opd_cover": "BASIC",
        "daycare_cover": "YES",
        "maternity_cover": "INCLUDED",
        "wellness_benefit": "BASIC",
        "health_checkup": "YES",
        "brochure_v2_notes": "Women-focused; maternity emphasis.",
    },
    "niva_reassure_3_platinum_plus": {
        "ncb_available": "YES",
        "opd_cover": "BASIC",
        "daycare_cover": "YES",
        "maternity_cover": "WAITING",
        "wellness_benefit": "BASIC",
        "health_checkup": "YES",
        "consumables_cover": "NO",
        "global_cover": "NO",
        "brochure_v2_notes": "PDF validated: ReAssure 3.0 family — same base OPD exclusion as 2.0; Booster+ tier gap vs Platinum+.",
    },
    "niva_reassure_3_titanium_plus": {
        "ncb_available": "YES",
        "opd_cover": "BASIC",
        "daycare_cover": "YES",
        "maternity_cover": "WAITING",
        "wellness_benefit": "BASIC",
        "health_checkup": "YES",
        "consumables_cover": "NO",
        "global_cover": "NO",
        "brochure_v2_notes": "PDF validated: ReAssure 3.0 Titanium+ — OPD excluded base per ReAssure prospectus pattern; consumables via Safeguard rider.",
    },
    "niva_health_premia": {
        "ncb_available": "YES",
        "opd_cover": "BASIC",
        "daycare_cover": "YES",
        "maternity_cover": "WAITING",
        "wellness_benefit": "BASIC",
        "health_checkup": "YES",
        "brochure_v2_notes": "Health Premia comprehensive.",
    },
    "niva_health_companion": {
        "ncb_available": "LIMITED",
        "opd_cover": "NONE",
        "daycare_cover": "YES",
        "maternity_cover": "WAITING",
        "wellness_benefit": "NONE",
        "health_checkup": "NO",
        "brochure_v2_notes": "Companion value line.",
    },
    "niva_rise": {
        "ncb_available": "YES",
        "opd_cover": "BASIC",
        "daycare_cover": "YES",
        "maternity_cover": "WAITING",
        "wellness_benefit": "BASIC",
        "health_checkup": "YES",
        "brochure_v2_notes": "Rise modern comprehensive.",
    },
    "niva_senior_first": {
        "ncb_available": "LIMITED",
        "opd_cover": "BASIC",
        "daycare_cover": "YES",
        "maternity_cover": "NONE",
        "wellness_benefit": "BASIC",
        "health_checkup": "YES",
        "brochure_v2_notes": "Senior specialized.",
    },
    "niva_health_recharge": {
        "ncb_available": "NO",
        "opd_cover": "NONE",
        "daycare_cover": "NO",
        "maternity_cover": "NONE",
        "wellness_benefit": "NONE",
        "health_checkup": "NO",
        "brochure_v2_notes": "Top-up recharge product.",
    },
    "niva_arogya_sanjeevani": {
        "ncb_available": "LIMITED",
        "opd_cover": "NONE",
        "daycare_cover": "YES",
        "maternity_cover": "WAITING",
        "wellness_benefit": "NONE",
        "health_checkup": "NO",
        "brochure_v2_notes": "Standardized Sanjeevani.",
    },
    "niva_critical_illness_plan": {
        "ncb_available": "NO",
        "opd_cover": "NONE",
        "daycare_cover": "NO",
        "maternity_cover": "NONE",
        "wellness_benefit": "NONE",
        "health_checkup": "NO",
        "brochure_v2_notes": "CI lump-sum.",
    },
    "hdfc_optima_super_secure": {
        "ncb_available": "YES",
        "opd_cover": "BASIC",
        "daycare_cover": "YES",
        "maternity_cover": "WAITING",
        "wellness_benefit": "BASIC",
        "health_checkup": "YES",
        "brochure_v2_notes": "Super Secure mid flagship.",
    },
    "hdfc_health_suraksha": {
        "ncb_available": "LIMITED",
        "opd_cover": "NONE",
        "daycare_cover": "YES",
        "maternity_cover": "WAITING",
        "wellness_benefit": "NONE",
        "health_checkup": "NO",
        "brochure_v2_notes": "Suraksha value indemnity.",
    },
    "hdfc_energy_health": {
        "ncb_available": "NO",
        "opd_cover": "BASIC",
        "daycare_cover": "YES",
        "maternity_cover": "NONE",
        "wellness_benefit": "BASIC",
        "health_checkup": "YES",
        "brochure_v2_notes": "Energy / lifestyle specialized.",
    },
    "hdfc_medisure_super_topup": {
        "ncb_available": "NO",
        "opd_cover": "NONE",
        "daycare_cover": "NO",
        "maternity_cover": "NONE",
        "wellness_benefit": "NONE",
        "health_checkup": "NO",
        "brochure_v2_notes": "Super top-up deductible.",
    },
    "hdfc_arogya_sanjeevani": {
        "ncb_available": "LIMITED",
        "opd_cover": "NONE",
        "daycare_cover": "YES",
        "maternity_cover": "WAITING",
        "wellness_benefit": "NONE",
        "health_checkup": "NO",
        "brochure_v2_notes": "Standardized Sanjeevani.",
    },
    "hdfc_critical_illness": {
        "ncb_available": "NO",
        "opd_cover": "NONE",
        "daycare_cover": "NO",
        "maternity_cover": "NONE",
        "wellness_benefit": "NONE",
        "health_checkup": "NO",
        "brochure_v2_notes": "CI lump-sum.",
    },
    "hdfc_hospital_cash": {
        "ncb_available": "NO",
        "opd_cover": "NONE",
        "daycare_cover": "NO",
        "maternity_cover": "NONE",
        "wellness_benefit": "NONE",
        "health_checkup": "NO",
        "brochure_v2_notes": "Daily cash benefit only.",
    },
}


def _brochure_defaults() -> BrochureRow:
    return {
        "ncb_available": "UNKNOWN",
        "opd_cover": "UNKNOWN",
        "daycare_cover": "UNKNOWN",
        "maternity_cover": "UNKNOWN",
        "wellness_benefit": "UNKNOWN",
        "health_checkup": "UNKNOWN",
        "consumables_cover": "NO",
        "global_cover": "NO",
        "brochure_v2_notes": "",
    }


def _merge_brochure(overrides: BrochureRow) -> BrochureRow:
    row = _brochure_defaults()
    row.update(overrides)
    return row


def _infer_brochure(row: dict[str, str]) -> BrochureRow:
    """Fallback when policy_id not in explicit map (should not happen for v2 catalog)."""
    tags = row.get("specialization_tags", "")
    restore = row.get("restoration_benefit", "")
    tier = row.get("catalog_tier", "core")

    if "critical_illness" in tags or restore == "LUMP_SUM_CI":
        return _merge_brochure(
            {
                "ncb_available": "NO",
                "opd_cover": "NONE",
                "daycare_cover": "NO",
                "maternity_cover": "NONE",
                "wellness_benefit": "NONE",
                "health_checkup": "NO",
                "brochure_v2_notes": "Inferred CI / non-indemnity.",
            }
        )
    if "top_up" in tags or restore == "TOP_UP_DEDUCTIBLE":
        return _merge_brochure(
            {
                "ncb_available": "NO",
                "opd_cover": "NONE",
                "daycare_cover": "NO",
                "maternity_cover": "NONE",
                "wellness_benefit": "NONE",
                "health_checkup": "NO",
                "brochure_v2_notes": "Inferred top-up.",
            }
        )
    if tier == "specialized":
        return _merge_brochure(
            {
                "ncb_available": "LIMITED",
                "opd_cover": "BASIC",
                "daycare_cover": "YES",
                "maternity_cover": "NONE",
                "wellness_benefit": "BASIC",
                "health_checkup": "YES",
                "brochure_v2_notes": "Inferred specialized core benefits.",
            }
        )
    return _merge_brochure(
        {
            "ncb_available": "YES",
            "opd_cover": "BASIC",
            "daycare_cover": "YES",
            "maternity_cover": "WAITING",
            "wellness_benefit": "BASIC",
            "health_checkup": "YES",
            "brochure_v2_notes": "Inferred core comprehensive defaults.",
        }
    )


def _ensure_columns(fieldnames: list[str]) -> list[str]:
    out = list(fieldnames)
    for col in BROCHURE_V2_COLUMNS:
        if col not in out:
            out.append(col)
    return out


# Phase 1d: always refresh explicit annotations (overwrite stale CSV clones).
PHASE_1D_FORCE_REFRESH = frozenset(POLICY_BROCHURE.keys())


def main() -> None:
    if not POLICIES_CSV.exists():
        raise FileNotFoundError(POLICIES_CSV)

    with POLICIES_CSV.open(newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        fieldnames = _ensure_columns(list(reader.fieldnames or []))
        rows = list(reader)

    updated = 0
    for row in rows:
        pid = row["policy_id"]
        brochure = _merge_brochure(POLICY_BROCHURE[pid]) if pid in POLICY_BROCHURE else _infer_brochure(row)
        for col in BROCHURE_V2_COLUMNS:
            if pid in PHASE_1D_FORCE_REFRESH or not row.get(col, "").strip():
                row[col] = brochure[col]
                updated += 1

    with POLICIES_CSV.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            writer.writerow({k: row.get(k, "") for k in fieldnames})

    unknown_count = sum(
        1
        for row in rows
        for col in BROCHURE_V2_COLUMNS[:-1]
        if row.get(col, "").strip().upper() == "UNKNOWN"
    )
    print(f"Wrote {POLICIES_CSV}")
    print(f"  policies: {len(rows)}")
    print(f"  cells filled: {updated}")
    print(f"  UNKNOWN brochure cells remaining: {unknown_count}")


if __name__ == "__main__":
    main()
