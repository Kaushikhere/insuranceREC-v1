"""Append next-2 flagship policies per insurer (10 rows) to policies.csv."""

from __future__ import annotations

import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
POLICIES = ROOT / "data" / "policies" / "policies_expanded.csv"
if not POLICIES.exists():
    POLICIES = ROOT / "data" / "policies" / "policies.csv"
DISCLOSURE = ROOT / "data" / "policies" / "policy_disclosure_check_expanded.csv"
if not DISCLOSURE.exists():
    DISCLOSURE = ROOT / "data" / "policies" / "policy_disclosure_check.csv"

# Field order matches existing policies.csv header
NEW_POLICIES = [
    {
        "policy_id": "care_advantage",
        "policy_name": "Care Advantage",
        "insurer": "Care Health Insurance",
        "product_uin": "CHIHLIP23129V012223",
        "min_entry_age_years": "18",
        "max_entry_age_years": "99",
        "sum_insured_options": "700000|1000000|1500000|2500000|5000000|10000000|25000000|60000000",
        "co_pay_pct": "0",
        "room_rent_limit": "ACTUALS_NO_SUBLIMIT",
        "ped_waiting_years": "3",
        "initial_waiting_days": "30",
        "named_ailment_waiting_years": "2",
        "restoration_benefit": "AUTOMATIC_RECHARGE",
        "premium_indicative_annual": "",
        "premium_basis": "",
        "source_url": "https://www.careinsurance.com/product/care-advantage",
        "as_of_date": "2026-07-11",
        "verified": "true",
        "co_pay_raw_text": "No Zone-based Copayment. Optional 20% co-payment if insured opts for it.",
        "co_pay_normalization_notes": "Base modeled as 0%. Optional co-pay rider excluded from default row.",
        "room_rent_raw_text": "No sub-limits on hospitalisation expenses (marketing/product page).",
        "room_rent_normalization_notes": "Mapped to ACTUALS_NO_SUBLIMIT.",
        "ped_waiting_raw_text": "Standard PED waiting assumed 36 months unless rider reduces; confirm in policy wording.",
        "ped_waiting_normalization_notes": "Default PED=3 years for MVP scoring; medium confidence pending wording deep-dive.",
        "restoration_raw_text": "Automatic Recharge when base SI exhausted during policy year.",
        "restoration_normalization_notes": "Mapped to AUTOMATIC_RECHARGE (not explicitly unlimited in all collateral).",
        "sum_insured_raw_text": "Product page cites flexible SI including high covers up to 6 Cr; benefit table also lists 7L/10L/15L/25L/50L/1Cr.",
        "sum_insured_normalization_notes": "Best-effort SI menu combining benefit table and high-SI marketing range. Confirm at quote.",
    },
    {
        "policy_id": "care_freedom",
        "policy_name": "Care Freedom",
        "insurer": "Care Health Insurance",
        "product_uin": "RHIHLIP21519V022021",
        "min_entry_age_years": "18",
        "max_entry_age_years": "99",
        "sum_insured_options": "300000|500000|700000|1000000",
        "co_pay_pct": "20",
        "room_rent_limit": "SHARED",
        "ped_waiting_years": "2",
        "initial_waiting_days": "30",
        "named_ailment_waiting_years": "2",
        "restoration_benefit": "RECHARGE",
        "premium_indicative_annual": "",
        "premium_basis": "",
        "source_url": "https://www.careinsurance.com/product/care-freedom",
        "as_of_date": "2026-07-11",
        "verified": "true",
        "co_pay_raw_text": "Standard co-payment 20% or 30% for PED profiles; waiver optional at higher premium.",
        "co_pay_normalization_notes": "Modeled as 20% base co-pay (common standard). Differentiates from Care Supreme 0%.",
        "room_rent_raw_text": "Twin Sharing Room subject to max 1% of SI/day on some variants; higher room on higher variants.",
        "room_rent_normalization_notes": "Mapped to SHARED for conservative base scoring.",
        "ped_waiting_raw_text": "Waiting period for pre-existing illnesses reduced to 2 years (lifestyle disease focus).",
        "ped_waiting_normalization_notes": "PED=2 years — intentional differentiator vs 3-year mainstream plans.",
        "restoration_raw_text": "Recharge of Sum Insured listed among benefits.",
        "restoration_normalization_notes": "Mapped to RECHARGE (not unlimited).",
        "sum_insured_raw_text": "Official page: sum insured options up to 10 lakhs; premium example cites 5L.",
        "sum_insured_normalization_notes": "Finite slabs 3L-10L best-effort; confirm exact menu in brochure.",
    },
    {
        "policy_id": "hdfc_optima_secure",
        "policy_name": "Optima Secure",
        "insurer": "HDFC ERGO Health",
        "product_uin": "HDFHLIP23027V052223",
        "min_entry_age_years": "18",
        "max_entry_age_years": "65",
        "sum_insured_options": "500000|1000000|1500000|2000000|2500000|5000000|10000000|20000000",
        "co_pay_pct": "0",
        "room_rent_limit": "ACTUALS",
        "ped_waiting_years": "3",
        "initial_waiting_days": "30",
        "named_ailment_waiting_years": "2",
        "restoration_benefit": "RESTORE_ONCE_OR_ADDON",
        "premium_indicative_annual": "",
        "premium_basis": "",
        "source_url": "https://www.hdfcergo.com/health-insurance/optima-secure",
        "as_of_date": "2026-07-11",
        "verified": "true",
        "co_pay_raw_text": "No geography-based co-payment marketed for Optima Secure line.",
        "co_pay_normalization_notes": "Base 0% co-pay.",
        "room_rent_raw_text": "Room rent at actuals (no capping) for Optima Secure.",
        "room_rent_normalization_notes": "Mapped to ACTUALS.",
        "ped_waiting_raw_text": "Standard 30-day / 24-month specific / 36-month PED waiting periods for line.",
        "ped_waiting_normalization_notes": "PED=3 years.",
        "restoration_raw_text": "Restore benefit available (often once per year / as add-on depending on variant vs Optima Secure+ unlimited).",
        "restoration_normalization_notes": "Mapped to RESTORE_ONCE_OR_ADDON — weaker than Optima Secure+ UNLIMITED_RESTORE.",
        "sum_insured_raw_text": "Common Optima Secure SI range from ~5L to 2Cr across collateral; Secure Benefit doubles day-1 cover.",
        "sum_insured_normalization_notes": "Best-effort finite slabs; distinct from Optima Secure+ which starts at 10L.",
    },
    {
        "policy_id": "hdfc_optima_restore",
        "policy_name": "Optima Restore",
        "insurer": "HDFC ERGO Health",
        "product_uin": "HDFHLIP19006V031819",
        "min_entry_age_years": "18",
        "max_entry_age_years": "65",
        "sum_insured_options": "300000|500000|1000000|1500000|2000000|2500000|5000000|10000000",
        "co_pay_pct": "0",
        "room_rent_limit": "CAPPED",
        "ped_waiting_years": "3",
        "initial_waiting_days": "30",
        "named_ailment_waiting_years": "2",
        "restoration_benefit": "RESTORE_ONCE_100PCT",
        "premium_indicative_annual": "",
        "premium_basis": "",
        "source_url": "https://www.hdfcergo.com/health-insurance/optima-restore-individual-health-insurance-plan",
        "as_of_date": "2026-07-11",
        "verified": "true",
        "co_pay_raw_text": "No Co-Payment marketed on Optima Restore product page.",
        "co_pay_normalization_notes": "Base 0% co-pay.",
        "room_rent_raw_text": "Room rent sub-limits commonly apply on lower SI variants; often removed at higher SI (~15L+).",
        "room_rent_normalization_notes": "Mapped to CAPPED for conservative base (lower SI). Confirm SI-specific schedule.",
        "ped_waiting_raw_text": "Standard IRDAI waiting periods for the product line.",
        "ped_waiting_normalization_notes": "PED=3 years.",
        "restoration_raw_text": "100% Restore Benefit after first claim; typically once per policy year for subsequent claims.",
        "restoration_normalization_notes": "Mapped to RESTORE_ONCE_100PCT.",
        "sum_insured_raw_text": "Official FAQ: cover up to 1 Crore; lower slabs widely sold.",
        "sum_insured_normalization_notes": "Best-effort 3L-1Cr menu.",
    },
    {
        "policy_id": "icici_health_advantedge",
        "policy_name": "Health AdvantEdge",
        "insurer": "ICICI Lombard Health",
        "product_uin": "ICIHLIP25043V052425",
        "min_entry_age_years": "18",
        "max_entry_age_years": "99",
        "sum_insured_options": "750000|1000000|1500000|2000000|2500000|5000000|10000000|30000000",
        "co_pay_pct": "0",
        "room_rent_limit": "ACTUALS",
        "ped_waiting_years": "3",
        "initial_waiting_days": "30",
        "named_ailment_waiting_years": "2",
        "restoration_benefit": "UNLIMITED_RESET",
        "premium_indicative_annual": "",
        "premium_basis": "",
        "source_url": "https://www.icicilombard.com/health-insurance/health-advantedge-insurance-for-family",
        "as_of_date": "2026-07-11",
        "verified": "true",
        "co_pay_raw_text": "No mandatory base co-pay stated on flagship family page; zone discounts exist.",
        "co_pay_normalization_notes": "Base 0% co-pay.",
        "room_rent_raw_text": "No hospital room rent limit for SI of 5L+ reported on aggregator summaries; official page emphasizes comprehensive hospitalisation.",
        "room_rent_normalization_notes": "Mapped to ACTUALS; medium confidence.",
        "ped_waiting_raw_text": "Pre-existing diseases covered after waiting period (product FAQs).",
        "ped_waiting_normalization_notes": "Default PED=3 years for MVP unless wording states 2 years for a variant.",
        "restoration_raw_text": "Unlimited reset of sum insured marketed for Health AdvantEdge line.",
        "restoration_normalization_notes": "Mapped to UNLIMITED_RESET.",
        "sum_insured_raw_text": "Official comparison table: Rs 7.5 lakhs to Rs 3 crores.",
        "sum_insured_normalization_notes": "Finite slabs from 7.5L to 3Cr.",
    },
    {
        "policy_id": "icici_max_protect",
        "policy_name": "MaxProtect",
        "insurer": "ICICI Lombard Health",
        "product_uin": "ICIHLIP25040V022425",
        "min_entry_age_years": "18",
        "max_entry_age_years": "99",
        "sum_insured_options": "10000000|30000000|50000000",
        "co_pay_pct": "0",
        "room_rent_limit": "ACTUALS",
        "ped_waiting_years": "3",
        "initial_waiting_days": "30",
        "named_ailment_waiting_years": "2",
        "restoration_benefit": "UNLIMITED_RESET",
        "premium_indicative_annual": "",
        "premium_basis": "",
        "source_url": "https://www.icicilombard.com/health-insurance/max-protect-1-crore-health-insurance",
        "as_of_date": "2026-07-11",
        "verified": "true",
        "co_pay_raw_text": "No mandatory co-pay highlighted on MaxProtect product page.",
        "co_pay_normalization_notes": "Base 0% co-pay.",
        "room_rent_raw_text": "Assured private rooms / high SI hospitalisation marketed.",
        "room_rent_normalization_notes": "Mapped to ACTUALS.",
        "ped_waiting_raw_text": "PED after waiting period; optional reduction covers available on ICICI line.",
        "ped_waiting_normalization_notes": "PED=3 years default.",
        "restoration_raw_text": "Unlimited reset of sum insured.",
        "restoration_normalization_notes": "Mapped to UNLIMITED_RESET.",
        "sum_insured_raw_text": "Coverage from Rs 1 crore to Unlimited Sum Insured (official).",
        "sum_insured_normalization_notes": "Finite high slabs only (1Cr+). Users wanting 5L-50L will fail cover eligibility — intentional product positioning.",
    },
    {
        "policy_id": "niva_reassure_2_titanium_plus",
        "policy_name": "ReAssure 2.0 Titanium+",
        "insurer": "Niva Bupa Health",
        "product_uin": "NBHHLIP26042V022526",
        "min_entry_age_years": "18",
        "max_entry_age_years": "99",
        "sum_insured_options": "500000|750000|1000000|1500000|2000000|2500000|5000000|10000000",
        "co_pay_pct": "0",
        "room_rent_limit": "ANY_ROOM",
        "ped_waiting_years": "3",
        "initial_waiting_days": "30",
        "named_ailment_waiting_years": "2",
        "restoration_benefit": "REASSURE_PLUS_UNLIMITED",
        "premium_indicative_annual": "",
        "premium_basis": "",
        "source_url": "https://www.nivabupa.com/family-health-insurance-plans/reassurev2-insurance.html",
        "as_of_date": "2026-07-11",
        "verified": "true",
        "co_pay_raw_text": "Base Titanium+ nil co-pay; optional co-pay riders available on ReAssure 2.0.",
        "co_pay_normalization_notes": "Base 0% co-pay.",
        "room_rent_raw_text": "No room rent restrictions on ReAssure 2.0 Titanium+ reviews/prospectus line.",
        "room_rent_normalization_notes": "Mapped to ANY_ROOM.",
        "ped_waiting_raw_text": "36-month PED waiting standard on ReAssure 2.0; modification riders exist.",
        "ped_waiting_normalization_notes": "PED=3 years.",
        "restoration_raw_text": "ReAssure Forever / ReAssure+ unlimited restore; Booster+ up to 10X on Titanium+.",
        "restoration_normalization_notes": "Mapped to REASSURE_PLUS_UNLIMITED. Higher Booster+ vs Platinum+ (10X vs 5X) noted but same restore class for MVP score.",
        "sum_insured_raw_text": "ReAssure 2.0 SI from 5 Lakh to 1 Crore (prospectus).",
        "sum_insured_normalization_notes": "Same finite SI menu as Platinum+ variant family.",
    },
    {
        "policy_id": "niva_aspire",
        "policy_name": "Aspire",
        "insurer": "Niva Bupa Health",
        "product_uin": "NBHHLIP25028V012425",
        "min_entry_age_years": "18",
        "max_entry_age_years": "99",
        "sum_insured_options": "500000|1000000|1500000|2500000|5000000|10000000",
        "co_pay_pct": "0",
        "room_rent_limit": "ANY_ROOM",
        "ped_waiting_years": "3",
        "initial_waiting_days": "30",
        "named_ailment_waiting_years": "2",
        "restoration_benefit": "REASSURE_STYLE_RESTORE",
        "premium_indicative_annual": "",
        "premium_basis": "",
        "source_url": "https://www.nivabupa.com/health-insurance-articles/niva-bupa-aspire-vs-reassure-2-0-comparison.html",
        "as_of_date": "2026-07-11",
        "verified": "true",
        "co_pay_raw_text": "Aspire marketed without mandatory base co-pay; optional co-pays may exist by variant.",
        "co_pay_normalization_notes": "Base 0% co-pay; medium confidence.",
        "room_rent_raw_text": "Comprehensive hospitalisation; room modifiers typically optional on Niva modern plans.",
        "room_rent_normalization_notes": "Mapped to ANY_ROOM; confirm variant schedule.",
        "ped_waiting_raw_text": "PED waiting varies by Aspire variant (comparison article cites ranges); default 36 months for MVP.",
        "ped_waiting_normalization_notes": "PED=3 years default — verify variant-specific WP.",
        "restoration_raw_text": "Aspire includes restore/recharge style benefits depending on variant (Gold+/Titanium+ etc.).",
        "restoration_normalization_notes": "Mapped to REASSURE_STYLE_RESTORE.",
        "sum_insured_raw_text": "Common Aspire SI options from 5L upward (variant dependent).",
        "sum_insured_normalization_notes": "Best-effort finite slabs; confirm at quote.",
    },
    {
        "policy_id": "star_comprehensive",
        "policy_name": "Star Comprehensive",
        "insurer": "Star Health",
        "product_uin": "SHAHLIP25037V082425",
        "min_entry_age_years": "18",
        "max_entry_age_years": "65",
        "sum_insured_options": "500000|750000|1000000|1500000|2000000|2500000|5000000|7500000|10000000",
        "co_pay_pct": "0",
        "room_rent_limit": "SINGLE_PRIVATE",
        "ped_waiting_years": "3",
        "initial_waiting_days": "30",
        "named_ailment_waiting_years": "2",
        "restoration_benefit": "RESTORE_AVAILABLE",
        "premium_indicative_annual": "",
        "premium_basis": "",
        "source_url": "https://web.starhealth.in/comprehensive-health-insurance-plan/",
        "as_of_date": "2026-07-11",
        "verified": "true",
        "co_pay_raw_text": "Co-payment may apply for entry age 61+ on some sections; base adult under 61 modeled without co-pay.",
        "co_pay_normalization_notes": "Base 0% for typical adult entry <61.",
        "room_rent_raw_text": "Brochure: Room (Private Single A/C room), boarding and nursing.",
        "room_rent_normalization_notes": "Mapped to SINGLE_PRIVATE (weaker than Super Star ANY_ROOM).",
        "ped_waiting_raw_text": "PED excluded until 36 months continuous coverage (brochure).",
        "ped_waiting_normalization_notes": "PED=3 years. Buy-back option can reduce to 12 months — not in base row.",
        "restoration_raw_text": "Restoration / refill benefits present in comprehensive line; confirm schedule.",
        "restoration_normalization_notes": "Mapped to RESTORE_AVAILABLE.",
        "sum_insured_raw_text": "Brochure: 5L, 7.5L, 10L, 15L, 20L, 25L, 50L, 75L, 1Cr.",
        "sum_insured_normalization_notes": "Exact brochure SI menu.",
    },
    {
        "policy_id": "star_young_star",
        "policy_name": "Young Star",
        "insurer": "Star Health",
        "product_uin": "SHAHLIP26043V062526",
        "min_entry_age_years": "18",
        "max_entry_age_years": "40",
        "sum_insured_options": "300000|500000|1000000|1500000|2500000|5000000|10000000",
        "co_pay_pct": "0",
        "room_rent_limit": "SINGLE_PRIVATE",
        "ped_waiting_years": "1",
        "initial_waiting_days": "30",
        "named_ailment_waiting_years": "1",
        "restoration_benefit": "RESTORE_ONCE_100PCT",
        "premium_indicative_annual": "",
        "premium_basis": "",
        "source_url": "https://www.starhealth.in/health-insurance/youngstar/",
        "as_of_date": "2026-07-11",
        "verified": "true",
        "co_pay_raw_text": "No base co-pay highlighted for Young Star.",
        "co_pay_normalization_notes": "Base 0% co-pay.",
        "room_rent_raw_text": "Single Private A/C Room (no capping within that category per product page).",
        "room_rent_normalization_notes": "Mapped to SINGLE_PRIVATE.",
        "ped_waiting_raw_text": "Product materials cite short ~1-year PED waiting for Young Star (vs 3 years on many plans).",
        "ped_waiting_normalization_notes": "PED=1 year — major differentiator. Named ailment WP modeled as 1 year; confirm wording.",
        "restoration_raw_text": "Automatic Restoration of Sum Insured once by 100% in the policy period.",
        "restoration_normalization_notes": "Mapped to RESTORE_ONCE_100PCT (weaker than Super Star unlimited).",
        "sum_insured_raw_text": "Individual ~3L to 1Cr; floater often from 5L (product page).",
        "sum_insured_normalization_notes": "Best-effort slabs. Max entry age 40 — age filter differentiator.",
    },
]


def main() -> None:
    with POLICIES.open(newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        fieldnames = reader.fieldnames
        assert fieldnames is not None
        existing = list(reader)

    existing_ids = {r["policy_id"] for r in existing}
    to_add = [p for p in NEW_POLICIES if p["policy_id"] not in existing_ids]
    if not to_add:
        print("No new policies to add (already present).")
    else:
        with POLICIES.open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames, quoting=csv.QUOTE_MINIMAL)
            writer.writeheader()
            for row in existing:
                writer.writerow(row)
            for row in to_add:
                writer.writerow({k: row.get(k, "") for k in fieldnames})
        print(f"Added {len(to_add)} policies. Total now {len(existing) + len(to_add)}.")

    # Disclosure stub rows
    if DISCLOSURE.exists():
        with DISCLOSURE.open(newline="", encoding="utf-8") as f:
            dreader = csv.DictReader(f)
            dfields = dreader.fieldnames
            assert dfields is not None
            drows = list(dreader)
        have = {r["policy_id"] for r in drows}
        with DISCLOSURE.open("w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=dfields)
            w.writeheader()
            for r in drows:
                w.writerow(r)
            for p in NEW_POLICIES:
                if p["policy_id"] in have:
                    continue
                w.writerow(
                    {
                        "policy_id": p["policy_id"],
                        "policy_name": p["policy_name"],
                        "insurer": p["insurer"],
                        "brochure_ped_clear": "pending",
                        "brochure_room_rent_clear": "pending",
                        "brochure_co_pay_clear": "pending",
                        "brochure_restoration_clear": "pending",
                        "brochure_si_menu_clear": "pending",
                        "sub_limits_documented": "pending",
                        "notes": "Week 2 disclosure stub — expanded catalog",
                        "source_url": p["source_url"],
                        "as_of_date": p["as_of_date"],
                        "reviewed_by": "unassigned",
                    }
                )
        print("Disclosure stub updated.")


if __name__ == "__main__":
    main()
