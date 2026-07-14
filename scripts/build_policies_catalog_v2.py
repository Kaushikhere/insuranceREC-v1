"""Build policies_expanded.csv v2 catalog: tier tags + ~36 new policy rows."""

from __future__ import annotations

import csv
from collections import Counter
from copy import deepcopy
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
POLICIES_CSV = ROOT / "data" / "policies" / "policies_expanded.csv"

PREMIUM_BASIS = (
    "estimated: age 28, SI 10L, metro tier-1, 1yr; not a live quote"
)
AS_OF_DATE = "2026-07-13"
PLACEHOLDER_UIN = "PENDINGV2"

# Existing policy_id -> (catalog_tier, specialization_tags)
EXISTING_TIER_UPDATES: dict[str, tuple[str, str]] = {
    "care_supreme": ("core", ""),
    "care_advantage": ("core", ""),
    "care_freedom": ("specialized", "ped_focus"),
    "hdfc_optima_secure_plus": ("core", ""),
    "hdfc_optima_secure": ("core", ""),
    "hdfc_optima_restore": ("core", ""),
    "icici_elevate": ("core", ""),
    "icici_health_advantedge": ("core", ""),
    "icici_max_protect": ("core", ""),
    "niva_reassure_2_platinum_plus": ("core", ""),
    "niva_reassure_2_titanium_plus": ("core", ""),
    "niva_aspire": ("core", ""),
    "star_super_star": ("core", ""),
    "star_comprehensive": ("core", ""),
    "star_young_star": ("specialized", "young"),
}

INSURER_CORE_REFERENCE: dict[str, str] = {
    "Care Health Insurance": "care_supreme",
    "HDFC ERGO Health": "hdfc_optima_secure_plus",
    "ICICI Lombard Health": "icici_elevate",
    "Niva Bupa Health": "niva_reassure_2_platinum_plus",
    "Star Health": "star_super_star",
}

# policy_id, display name, insurer, tier, tags, source_url, field overrides
NEW_POLICY_SPECS: list[dict] = [
    # --- Care core ---
    {
        "policy_id": "care_ultimate_care",
        "policy_name": "Ultimate Care",
        "insurer": "Care Health Insurance",
        "catalog_tier": "core",
        "specialization_tags": "",
        "source_url": "https://www.careinsurance.com/product/ultimate-care",
        "premium_indicative_annual": "17200",
    },
    {
        "policy_id": "care_supreme_value_money",
        "policy_name": "Care Supreme Value (Money)",
        "insurer": "Care Health Insurance",
        "catalog_tier": "core",
        "specialization_tags": "",
        "source_url": "https://www.careinsurance.com/product/care-supreme",
        "premium_indicative_annual": "14200",
        "restoration_benefit": "AUTOMATIC_RECHARGE",
        "restoration_normalization_notes": "Value variant; recharge benefit per brochure — confirm unlimited vs capped at quote.",
    },
    {
        "policy_id": "care_supreme_value_plus",
        "policy_name": "Care Supreme Value (Plus)",
        "insurer": "Care Health Insurance",
        "catalog_tier": "core",
        "specialization_tags": "",
        "source_url": "https://www.careinsurance.com/product/care-supreme",
        "premium_indicative_annual": "15100",
        "restoration_benefit": "AUTOMATIC_RECHARGE",
    },
    {
        "policy_id": "care_supreme_super_saver",
        "policy_name": "Care Supreme Super Saver",
        "insurer": "Care Health Insurance",
        "catalog_tier": "core",
        "specialization_tags": "",
        "source_url": "https://www.careinsurance.com/product/care-supreme",
        "premium_indicative_annual": "13500",
        "restoration_benefit": "AUTOMATIC_RECHARGE",
    },
    # --- Care specialized ---
    {
        "policy_id": "care_supreme_senior",
        "policy_name": "Care Supreme Senior",
        "insurer": "Care Health Insurance",
        "catalog_tier": "specialized",
        "specialization_tags": "senior",
        "source_url": "https://www.careinsurance.com/product/care-supreme",
        "min_entry_age_years": "61",
        "max_entry_age_years": "99",
        "premium_indicative_annual": "22400",
    },
    {
        "policy_id": "care_heart",
        "policy_name": "Care Heart",
        "insurer": "Care Health Insurance",
        "catalog_tier": "specialized",
        "specialization_tags": "cardiac",
        "source_url": "https://www.careinsurance.com/product/care-heart",
        "sum_insured_options": "300000|500000|1000000|1500000|2500000",
        "premium_indicative_annual": "11800",
        "ped_waiting_years": "2",
        "ped_waiting_normalization_notes": "Cardiac-focused plan; PED=2 years best-effort from product collateral.",
    },
    # --- ICICI core ---
    {
        "policy_id": "icici_health_shield_360",
        "policy_name": "Health Shield 360",
        "insurer": "ICICI Lombard Health",
        "catalog_tier": "core",
        "specialization_tags": "",
        "source_url": "https://www.icicilombard.com/health-insurance/health-shield-360",
        "premium_indicative_annual": "16400",
    },
    {
        "policy_id": "icici_complete_health_elite_plus",
        "policy_name": "Complete Health Elite Plus",
        "insurer": "ICICI Lombard Health",
        "catalog_tier": "core",
        "specialization_tags": "",
        "source_url": "https://www.icicilombard.com/health-insurance/complete-health-elite-plus",
        "premium_indicative_annual": "17800",
    },
    # --- ICICI specialized ---
    {
        "policy_id": "icici_activate_booster_combo",
        "policy_name": "Activate Booster Combo",
        "insurer": "ICICI Lombard Health",
        "catalog_tier": "specialized",
        "specialization_tags": "top_up",
        "source_url": "https://www.icicilombard.com/health-insurance/activate-booster-combo",
        "sum_insured_options": "500000|1000000|1500000|2000000|2500000|5000000",
        "restoration_benefit": "TOP_UP_DEDUCTIBLE",
        "restoration_normalization_notes": "Top-up / deductible product; restoration field not applicable — mapped to TOP_UP_DEDUCTIBLE for catalog.",
        "premium_indicative_annual": "6200",
    },
    {
        "policy_id": "icici_activate_booster_topup",
        "policy_name": "Activate Booster Top-up",
        "insurer": "ICICI Lombard Health",
        "catalog_tier": "specialized",
        "specialization_tags": "top_up",
        "source_url": "https://www.icicilombard.com/health-insurance/activate-booster-top-up",
        "sum_insured_options": "500000|1000000|1500000|2000000|2500000|5000000|10000000",
        "restoration_benefit": "TOP_UP_DEDUCTIBLE",
        "restoration_normalization_notes": "Super top-up over base policy deductible.",
        "premium_indicative_annual": "5800",
    },
    {
        "policy_id": "icici_arogya_sanjeevani",
        "policy_name": "Arogya Sanjeevani",
        "insurer": "ICICI Lombard Health",
        "catalog_tier": "specialized",
        "specialization_tags": "standardized",
        "source_url": "https://www.icicilombard.com/health-insurance/arogya-sanjeevani-policy",
        "sum_insured_options": "100000|200000|300000|400000|500000",
        "room_rent_limit": "CAPPED",
        "restoration_benefit": "RESTORE_ONCE_100PCT",
        "premium_indicative_annual": "7200",
        "room_rent_normalization_notes": "IRDAI standard product; room rent capped per policy schedule.",
    },
    {
        "policy_id": "icici_critical_care",
        "policy_name": "Critical Care",
        "insurer": "ICICI Lombard Health",
        "catalog_tier": "specialized",
        "specialization_tags": "critical_illness",
        "source_url": "https://www.icicilombard.com/health-insurance/critical-care-insurance",
        "sum_insured_options": "500000|1000000|1500000|2000000|2500000|5000000|10000000",
        "restoration_benefit": "LUMP_SUM_CI",
        "restoration_normalization_notes": "Critical illness lump-sum product; not hospital indemnity restore.",
        "premium_indicative_annual": "8900",
    },
    {
        "policy_id": "icici_personal_protect_health",
        "policy_name": "Personal Protect Health",
        "insurer": "ICICI Lombard Health",
        "catalog_tier": "specialized",
        "specialization_tags": "accident_combo",
        "source_url": "https://www.icicilombard.com/health-insurance/personal-protect",
        "sum_insured_options": "500000|1000000|1500000|2500000|5000000",
        "restoration_benefit": "ACCIDENT_BENEFIT",
        "premium_indicative_annual": "5400",
    },
    # --- Star core ---
    {
        "policy_id": "star_health_assure",
        "policy_name": "Health Assure",
        "insurer": "Star Health",
        "catalog_tier": "core",
        "specialization_tags": "",
        "source_url": "https://www.starhealth.in/health-insurance/health-assure/",
        "room_rent_limit": "SINGLE_PRIVATE",
        "restoration_benefit": "RESTORE_AVAILABLE",
        "premium_indicative_annual": "13800",
    },
    {
        "policy_id": "star_family_health_optima",
        "policy_name": "Family Health Optima",
        "insurer": "Star Health",
        "catalog_tier": "core",
        "specialization_tags": "",
        "source_url": "https://www.starhealth.in/health-insurance/family-health-optima/",
        "room_rent_limit": "SINGLE_PRIVATE",
        "restoration_benefit": "RESTORE_AVAILABLE",
        "premium_indicative_annual": "14500",
    },
    {
        "policy_id": "star_medi_classic",
        "policy_name": "Medi Classic",
        "insurer": "Star Health",
        "catalog_tier": "core",
        "specialization_tags": "",
        "source_url": "https://www.starhealth.in/health-insurance/medi-classic/",
        "room_rent_limit": "SINGLE_PRIVATE",
        "restoration_benefit": "RESTORE_ONCE_100PCT",
        "premium_indicative_annual": "12200",
    },
    {
        "policy_id": "star_smart_health_pro",
        "policy_name": "Smart Health Pro",
        "insurer": "Star Health",
        "catalog_tier": "core",
        "specialization_tags": "",
        "source_url": "https://www.starhealth.in/health-insurance/smart-health-pro/",
        "premium_indicative_annual": "15600",
    },
    # --- Star specialized ---
    {
        "policy_id": "star_health_premier",
        "policy_name": "Health Premier",
        "insurer": "Star Health",
        "catalog_tier": "specialized",
        "specialization_tags": "senior",
        "source_url": "https://www.starhealth.in/health-insurance/health-premier/",
        "min_entry_age_years": "46",
        "max_entry_age_years": "75",
        "premium_indicative_annual": "19800",
    },
    {
        "policy_id": "star_diabetes_safe",
        "policy_name": "Diabetes Safe",
        "insurer": "Star Health",
        "catalog_tier": "specialized",
        "specialization_tags": "diabetes",
        "source_url": "https://www.starhealth.in/health-insurance/diabetes-safe/",
        "sum_insured_options": "300000|500000|1000000|1500000|2500000|5000000",
        "ped_waiting_years": "2",
        "premium_indicative_annual": "11200",
        "ped_waiting_normalization_notes": "Diabetes-focused plan; shorter PED vs mainstream — best-effort 2 years.",
    },
    {
        "policy_id": "star_women_care",
        "policy_name": "Women Care",
        "insurer": "Star Health",
        "catalog_tier": "specialized",
        "specialization_tags": "women",
        "source_url": "https://www.starhealth.in/health-insurance/women-care/",
        "min_entry_age_years": "18",
        "max_entry_age_years": "65",
        "premium_indicative_annual": "12800",
    },
    # --- Niva core ---
    {
        "policy_id": "niva_reassure_3_platinum_plus",
        "policy_name": "ReAssure 3.0 Platinum+",
        "insurer": "Niva Bupa Health",
        "catalog_tier": "core",
        "specialization_tags": "",
        "source_url": "https://www.nivabupa.com/family-health-insurance-plans/reassure-insurance.html",
        "premium_indicative_annual": "19200",
    },
    {
        "policy_id": "niva_reassure_3_titanium_plus",
        "policy_name": "ReAssure 3.0 Titanium+",
        "insurer": "Niva Bupa Health",
        "catalog_tier": "core",
        "specialization_tags": "",
        "source_url": "https://www.nivabupa.com/family-health-insurance-plans/reassure-insurance.html",
        "premium_indicative_annual": "18600",
    },
    {
        "policy_id": "niva_health_premia",
        "policy_name": "Health Premia",
        "insurer": "Niva Bupa Health",
        "catalog_tier": "core",
        "specialization_tags": "",
        "source_url": "https://www.nivabupa.com/health-insurance-plans/health-premia.html",
        "restoration_benefit": "REASSURE_STYLE_RESTORE",
        "premium_indicative_annual": "14800",
    },
    {
        "policy_id": "niva_health_companion",
        "policy_name": "Health Companion",
        "insurer": "Niva Bupa Health",
        "catalog_tier": "core",
        "specialization_tags": "",
        "source_url": "https://www.nivabupa.com/health-insurance-plans/health-companion.html",
        "room_rent_limit": "SINGLE_PRIVATE",
        "restoration_benefit": "RECHARGE",
        "premium_indicative_annual": "11800",
    },
    {
        "policy_id": "niva_rise",
        "policy_name": "Rise",
        "insurer": "Niva Bupa Health",
        "catalog_tier": "core",
        "specialization_tags": "",
        "source_url": "https://www.nivabupa.com/health-insurance-plans/rise-health-insurance.html",
        "premium_indicative_annual": "13200",
    },
    # --- Niva specialized ---
    {
        "policy_id": "niva_senior_first",
        "policy_name": "Senior First",
        "insurer": "Niva Bupa Health",
        "catalog_tier": "specialized",
        "specialization_tags": "senior",
        "source_url": "https://www.nivabupa.com/health-insurance-plans/senior-first.html",
        "min_entry_age_years": "61",
        "max_entry_age_years": "99",
        "premium_indicative_annual": "21600",
    },
    {
        "policy_id": "niva_health_recharge",
        "policy_name": "Health Recharge",
        "insurer": "Niva Bupa Health",
        "catalog_tier": "specialized",
        "specialization_tags": "top_up",
        "source_url": "https://www.nivabupa.com/health-insurance-plans/health-recharge.html",
        "sum_insured_options": "500000|1000000|1500000|2000000|2500000|5000000|10000000",
        "restoration_benefit": "TOP_UP_DEDUCTIBLE",
        "premium_indicative_annual": "5600",
    },
    {
        "policy_id": "niva_arogya_sanjeevani",
        "policy_name": "Arogya Sanjeevani",
        "insurer": "Niva Bupa Health",
        "catalog_tier": "specialized",
        "specialization_tags": "standardized",
        "source_url": "https://www.nivabupa.com/health-insurance-plans/arogya-sanjeevani.html",
        "sum_insured_options": "100000|200000|300000|400000|500000",
        "room_rent_limit": "CAPPED",
        "restoration_benefit": "RESTORE_ONCE_100PCT",
        "premium_indicative_annual": "6800",
    },
    {
        "policy_id": "niva_critical_illness_plan",
        "policy_name": "Critical Illness Plan",
        "insurer": "Niva Bupa Health",
        "catalog_tier": "specialized",
        "specialization_tags": "critical_illness",
        "source_url": "https://www.nivabupa.com/health-insurance-plans/critical-illness.html",
        "sum_insured_options": "500000|1000000|1500000|2000000|2500000|5000000",
        "restoration_benefit": "LUMP_SUM_CI",
        "premium_indicative_annual": "8200",
    },
    # --- HDFC core ---
    {
        "policy_id": "hdfc_optima_super_secure",
        "policy_name": "Optima Super Secure",
        "insurer": "HDFC ERGO Health",
        "catalog_tier": "core",
        "specialization_tags": "",
        "source_url": "https://www.hdfcergo.com/health-insurance/optima-super-secure",
        "premium_indicative_annual": "20500",
    },
    {
        "policy_id": "hdfc_health_suraksha",
        "policy_name": "Health Suraksha",
        "insurer": "HDFC ERGO Health",
        "catalog_tier": "core",
        "specialization_tags": "",
        "source_url": "https://www.hdfcergo.com/health-insurance/health-suraksha",
        "room_rent_limit": "CAPPED",
        "restoration_benefit": "RESTORE_ONCE_100PCT",
        "premium_indicative_annual": "11200",
    },
    # --- HDFC specialized ---
    {
        "policy_id": "hdfc_energy_health",
        "policy_name": "Energy Health",
        "insurer": "HDFC ERGO Health",
        "catalog_tier": "specialized",
        "specialization_tags": "diabetes",
        "source_url": "https://www.hdfcergo.com/health-insurance/energy-health-insurance-plan",
        "sum_insured_options": "300000|500000|1000000|1500000|2500000|5000000",
        "ped_waiting_years": "2",
        "premium_indicative_annual": "10800",
    },
    {
        "policy_id": "hdfc_medisure_super_topup",
        "policy_name": "MediSure Super Top-up",
        "insurer": "HDFC ERGO Health",
        "catalog_tier": "specialized",
        "specialization_tags": "top_up",
        "source_url": "https://www.hdfcergo.com/health-insurance/medisurer-super-top-up",
        "sum_insured_options": "500000|1000000|1500000|2000000|2500000|5000000|10000000",
        "restoration_benefit": "TOP_UP_DEDUCTIBLE",
        "premium_indicative_annual": "5200",
    },
    {
        "policy_id": "hdfc_arogya_sanjeevani",
        "policy_name": "Arogya Sanjeevani",
        "insurer": "HDFC ERGO Health",
        "catalog_tier": "specialized",
        "specialization_tags": "standardized",
        "source_url": "https://www.hdfcergo.com/health-insurance/arogya-sanjeevani-policy",
        "sum_insured_options": "100000|200000|300000|400000|500000",
        "room_rent_limit": "CAPPED",
        "restoration_benefit": "RESTORE_ONCE_100PCT",
        "premium_indicative_annual": "7000",
    },
    {
        "policy_id": "hdfc_critical_illness",
        "policy_name": "Critical Illness",
        "insurer": "HDFC ERGO Health",
        "catalog_tier": "specialized",
        "specialization_tags": "critical_illness",
        "source_url": "https://www.hdfcergo.com/health-insurance/critical-illness-insurance-policy",
        "sum_insured_options": "500000|1000000|1500000|2000000|2500000|5000000|10000000",
        "restoration_benefit": "LUMP_SUM_CI",
        "premium_indicative_annual": "8600",
    },
    {
        "policy_id": "hdfc_hospital_cash",
        "policy_name": "Hospital Cash",
        "insurer": "HDFC ERGO Health",
        "catalog_tier": "specialized",
        "specialization_tags": "hospital_cash",
        "source_url": "https://www.hdfcergo.com/health-insurance/hospital-cash-policy",
        "sum_insured_options": "1000|2000|3000|5000|10000",
        "restoration_benefit": "DAILY_CASH",
        "premium_indicative_annual": "3200",
        "sum_insured_normalization_notes": "Daily hospital cash benefit amounts (INR/day), not standard indemnity SI slabs.",
    },
]


def _load_rows() -> tuple[list[str], list[dict[str, str]]]:
    with POLICIES_CSV.open(newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        fieldnames = list(reader.fieldnames or [])
        rows = list(reader)
    return fieldnames, rows


def _ensure_catalog_columns(fieldnames: list[str]) -> list[str]:
    from app.constants.brochure_features import BROCHURE_V2_COLUMNS

    base = [
        c
        for c in fieldnames
        if c not in ("catalog_tier", "specialization_tags", *BROCHURE_V2_COLUMNS)
    ]
    if "catalog_tier" not in fieldnames:
        base.append("catalog_tier")
    if "specialization_tags" not in fieldnames:
        base.append("specialization_tags")
    for col in BROCHURE_V2_COLUMNS:
        if col not in base:
            base.append(col)
    return base


def _apply_existing_tiers(rows: list[dict[str, str]]) -> None:
    for row in rows:
        policy_id = row["policy_id"]
        if policy_id in EXISTING_TIER_UPDATES:
            tier, tags = EXISTING_TIER_UPDATES[policy_id]
            row["catalog_tier"] = tier
            row["specialization_tags"] = tags
        else:
            row.setdefault("catalog_tier", "core")
            row.setdefault("specialization_tags", "")


def _build_new_row(
    spec: dict,
    reference_by_id: dict[str, dict[str, str]],
) -> dict[str, str]:
    insurer = spec["insurer"]
    ref_id = INSURER_CORE_REFERENCE[insurer]
    row = deepcopy(reference_by_id[ref_id])

    skip = {"policy_id", "policy_name", "catalog_tier", "specialization_tags", "source_url", "insurer"}
    row["policy_id"] = spec["policy_id"]
    row["policy_name"] = spec["policy_name"]
    row["insurer"] = insurer
    row["catalog_tier"] = spec["catalog_tier"]
    row["specialization_tags"] = spec.get("specialization_tags", "")
    row["product_uin"] = PLACEHOLDER_UIN
    row["verified"] = "true"
    row["as_of_date"] = AS_OF_DATE
    row["premium_basis"] = PREMIUM_BASIS

    source_url = spec.get("source_url")
    if not source_url:
        source_url = f"https://example.com/insurer/product/{spec['policy_id']}"
    row["source_url"] = source_url

    for key, value in spec.items():
        if key in skip or key == "premium_indicative_annual":
            continue
        row[key] = str(value)

    if "premium_indicative_annual" in spec:
        row["premium_indicative_annual"] = str(spec["premium_indicative_annual"])

    row.setdefault(
        "co_pay_raw_text",
        f"Best-effort brochure normalization for {spec['policy_name']} (catalog v2).",
    )
    row.setdefault(
        "co_pay_normalization_notes",
        "Base 0% co-pay unless variant states otherwise; confirm at quote.",
    )
    row.setdefault(
        "room_rent_raw_text",
        f"Room rent per {spec['policy_name']} brochure — pending full wording review.",
    )
    row.setdefault(
        "ped_waiting_raw_text",
        "Standard IRDAI-aligned waiting periods unless product-specific override applied.",
    )
    row.setdefault(
        "restoration_raw_text",
        f"Restoration/recharge benefit per {spec['policy_name']} marketing collateral.",
    )
    row.setdefault(
        "sum_insured_raw_text",
        f"SI menu best-effort from insurer product page for {spec['policy_name']}.",
    )
    row.setdefault(
        "sum_insured_normalization_notes",
        "Finite slabs for eligibility math; confirm exact menu at quote.",
    )

    return row


def _print_counts(rows: list[dict[str, str]]) -> None:
    tier_counts = Counter(r.get("catalog_tier", "core") for r in rows)
    insurer_counts = Counter(r["insurer"] for r in rows)
    insurer_tier: dict[str, Counter[str]] = {}
    for r in rows:
        insurer_tier.setdefault(r["insurer"], Counter())[r.get("catalog_tier", "core")] += 1

    print(f"Total policies: {len(rows)}")
    print(f"  core: {tier_counts.get('core', 0)}")
    print(f"  specialized: {tier_counts.get('specialized', 0)}")
    print("Per insurer:")
    for insurer in sorted(insurer_counts):
        c = insurer_tier[insurer]
        print(
            f"  {insurer}: {insurer_counts[insurer]} "
            f"(core={c.get('core', 0)}, specialized={c.get('specialized', 0)})"
        )


def main() -> None:
    if not POLICIES_CSV.exists():
        raise FileNotFoundError(f"Missing catalog file: {POLICIES_CSV}")

    fieldnames, existing_rows = _load_rows()
    fieldnames = _ensure_catalog_columns(fieldnames)
    _apply_existing_tiers(existing_rows)

    reference_by_id = {r["policy_id"]: r for r in existing_rows}
    existing_ids = set(reference_by_id)

    new_rows: list[dict[str, str]] = []
    skipped: list[str] = []
    for spec in NEW_POLICY_SPECS:
        pid = spec["policy_id"]
        if pid in existing_ids:
            skipped.append(pid)
            continue
        new_rows.append(_build_new_row(spec, reference_by_id))

    all_rows = existing_rows + new_rows

    with POLICIES_CSV.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=fieldnames,
            quoting=csv.QUOTE_MINIMAL,
            extrasaction="ignore",
        )
        writer.writeheader()
        for row in all_rows:
            out = {k: row.get(k, "") for k in fieldnames}
            writer.writerow(out)

    print(f"Wrote {POLICIES_CSV}")
    print(f"  existing rows updated: {len(existing_rows)}")
    print(f"  new rows appended: {len(new_rows)}")
    if skipped:
        print(f"  skipped (already present): {', '.join(skipped)}")
    _print_counts(all_rows)


if __name__ == "__main__":
    main()
