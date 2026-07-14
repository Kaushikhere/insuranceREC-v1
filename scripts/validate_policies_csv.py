"""Day 2 gate: validate policies.csv loads and joins to review baseline."""

from __future__ import annotations

import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.constants.brochure_features import (
    BROCHURE_V2_COLUMNS,
    VALID_MATERNITY,
    VALID_NCB,
    VALID_OPD,
    VALID_TRI,
    VALID_WELLNESS,
)

POLICIES_CSV = ROOT / "data" / "policies" / "policies_expanded.csv"
if not POLICIES_CSV.exists():
    POLICIES_CSV = ROOT / "data" / "policies" / "policies.csv"
MAP_CSV = ROOT / "data" / "policies" / "INSURER_NAME_MAP.csv"
REVIEW_BASELINE = ROOT / "data" / "processed" / "review_baseline_frozen.csv"

BROCHURE_VALIDATORS: dict[str, frozenset[str]] = {
    "ncb_available": VALID_NCB,
    "opd_cover": VALID_OPD,
    "daycare_cover": VALID_TRI,
    "maternity_cover": VALID_MATERNITY,
    "wellness_benefit": VALID_WELLNESS,
    "health_checkup": VALID_TRI,
    "consumables_cover": VALID_TRI,
    "global_cover": VALID_TRI,
}


def load_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def main() -> int:
    errors: list[str] = []

    if not POLICIES_CSV.exists():
        errors.append(f"Missing {POLICIES_CSV}")
    if not MAP_CSV.exists():
        errors.append(f"Missing {MAP_CSV}")
    if errors:
        for e in errors:
            print(f"FAIL: {e}")
        return 1

    policies = load_csv(POLICIES_CSV)
    name_map = load_csv(MAP_CSV)
    review_rows = load_csv(REVIEW_BASELINE)
    review_insurers = {r["insurer"] for r in review_rows}

    if len(policies) < 45:
        errors.append(f"Expected at least 45 policies (v2 catalog), got {len(policies)}")

    core_count = sum(1 for p in policies if p.get("catalog_tier", "core") == "core")
    if core_count < 25:
        errors.append(f"Expected at least 25 core policies, got {core_count}")

    policy_ids = [p["policy_id"] for p in policies]
    if len(policy_ids) != len(set(policy_ids)):
        errors.append("Duplicate policy_id values")

    header = set(policies[0].keys()) if policies else set()
    for col in BROCHURE_V2_COLUMNS:
        if col not in header:
            errors.append(f"Missing brochure v2 column: {col}")

    map_review = {r["policy_insurer_name"]: r["review_insurer_name"] for r in name_map}
    for p in policies:
        insurer = p["insurer"]
        if insurer not in map_review:
            errors.append(f"Insurer not in name map: {insurer}")
        elif map_review[insurer] not in review_insurers:
            errors.append(f"Mapped insurer not in review baseline: {map_review[insurer]}")
        if p.get("verified", "").lower() != "true":
            errors.append(f"Policy not verified: {p['policy_id']}")
        tier = p.get("catalog_tier", "core").strip().lower()
        if tier not in {"core", "specialized"}:
            errors.append(f"Invalid catalog_tier for {p['policy_id']}: {tier}")
        si = p.get("sum_insured_options", "")
        parts = [x.strip() for x in si.split("|") if x.strip()]
        if not parts:
            errors.append(f"Empty sum_insured_options: {p['policy_id']}")
        else:
            for part in parts:
                if not part.isdigit():
                    errors.append(f"Non-numeric SI '{part}' in {p['policy_id']}")
        for col, valid in BROCHURE_VALIDATORS.items():
            raw = p.get(col, "").strip().upper()
            if not raw or raw == "UNKNOWN":
                errors.append(f"Missing brochure field {col} for {p['policy_id']}")
            elif raw not in valid:
                errors.append(f"Invalid {col}='{raw}' for {p['policy_id']}")

    insurers_in_policies = {p["insurer"] for p in policies}
    if len(insurers_in_policies) != 5:
        errors.append("Expected 5 distinct insurers in policies.csv")

    counts = {}
    core_counts = {}
    for p in policies:
        counts[p["insurer"]] = counts.get(p["insurer"], 0) + 1
        if p.get("catalog_tier", "core") == "core":
            core_counts[p["insurer"]] = core_counts.get(p["insurer"], 0) + 1
    for insurer, n in counts.items():
        if n < 5:
            errors.append(f"Expected >=5 policies for {insurer}, got {n}")
        if core_counts.get(insurer, 0) < 4:
            errors.append(f"Expected >=4 core policies for {insurer}, got {core_counts.get(insurer, 0)}")

    if errors:
        print("Day 2 policy dataset validation FAILED:")
        for e in errors:
            print(f"  - {e}")
        return 1

    print("Policy dataset validation OK")
    print(f"  policies: {len(policies)}")
    print(f"  core policies: {core_count}")
    print(f"  per insurer: {dict(sorted(counts.items()))}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
