"""
Day 3 — policy eligibility filter (not ranking).

Hard filters: age, minimum cover (max SI >= cover_wanted), OVER_BUDGET.
Soft flag: UNKNOWN premium stays eligible unless budget_strict=True.

selected_cover = min(SI option where option >= cover_wanted)
"""

from __future__ import annotations

import csv
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from app.constants.brochure_features import (
    normalize_maternity,
    normalize_ncb,
    normalize_opd,
    normalize_tri,
    normalize_wellness,
)
from app.constants.policy_catalog import (
    CatalogTier,
    is_in_default_ranking_pool,
    parse_catalog_tier,
    parse_specialization_tags,
)

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_POLICIES_CSV = PROJECT_ROOT / "data" / "policies" / "policies_expanded.csv"
# Prefer expanded catalog (v2: 40+ policies). Fall back to legacy 5-policy file if needed.
_LEGACY_POLICIES_CSV = PROJECT_ROOT / "data" / "policies" / "policies.csv"

BudgetStatus = Literal["WITHIN_BUDGET", "OVER_BUDGET", "UNKNOWN"]
ExcludedReason = Literal[
    "age_out_of_range",
    "insufficient_cover",
    "over_budget",
    "premium_unknown_strict",
    "specialized_product",
]


@dataclass(frozen=True)
class PolicyRecord:
    policy_id: str
    policy_name: str
    insurer: str
    product_uin: str
    min_entry_age_years: int
    max_entry_age_years: int
    sum_insured_options: tuple[int, ...]
    co_pay_pct: int
    room_rent_limit: str
    ped_waiting_years: int
    initial_waiting_days: int
    named_ailment_waiting_years: int
    restoration_benefit: str
    premium_indicative_annual: int | None
    premium_basis: str | None
    source_url: str
    as_of_date: str
    verified: bool
    catalog_tier: CatalogTier = "core"
    specialization_tags: tuple[str, ...] = ()
    ncb_available: str = "UNKNOWN"
    opd_cover: str = "UNKNOWN"
    daycare_cover: str = "UNKNOWN"
    maternity_cover: str = "UNKNOWN"
    wellness_benefit: str = "UNKNOWN"
    health_checkup: str = "UNKNOWN"
    consumables_cover: str = "UNKNOWN"
    global_cover: str = "UNKNOWN"


@dataclass(frozen=True)
class PolicyEligibilityResult:
    policy: PolicyRecord
    eligible: bool
    selected_cover: int | None
    budget_status: BudgetStatus
    excluded_reason: ExcludedReason | None


def parse_sum_insured_options(raw: str) -> tuple[int, ...]:
    parts = [p.strip() for p in raw.split("|") if p.strip()]
    return tuple(int(p) for p in parts)


def _parse_optional_int(raw: str | None) -> int | None:
    if raw is None or str(raw).strip() == "":
        return None
    return int(raw)


def load_policies(csv_path: Path | None = None) -> tuple[PolicyRecord, ...]:
    path = csv_path or DEFAULT_POLICIES_CSV
    if csv_path is None and not path.exists() and _LEGACY_POLICIES_CSV.exists():
        path = _LEGACY_POLICIES_CSV
    policies: list[PolicyRecord] = []
    with path.open(newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            policies.append(
                PolicyRecord(
                    policy_id=row["policy_id"],
                    policy_name=row["policy_name"],
                    insurer=row["insurer"],
                    product_uin=row["product_uin"],
                    min_entry_age_years=int(row["min_entry_age_years"]),
                    max_entry_age_years=int(row["max_entry_age_years"]),
                    sum_insured_options=parse_sum_insured_options(row["sum_insured_options"]),
                    co_pay_pct=int(row["co_pay_pct"]),
                    room_rent_limit=row["room_rent_limit"],
                    ped_waiting_years=int(row["ped_waiting_years"]),
                    initial_waiting_days=int(row["initial_waiting_days"]),
                    named_ailment_waiting_years=int(row["named_ailment_waiting_years"]),
                    restoration_benefit=row["restoration_benefit"],
                    premium_indicative_annual=_parse_optional_int(row.get("premium_indicative_annual")),
                    premium_basis=row.get("premium_basis") or None,
                    source_url=row["source_url"],
                    as_of_date=row["as_of_date"],
                    verified=str(row.get("verified", "")).lower() == "true",
                    catalog_tier=parse_catalog_tier(row.get("catalog_tier")),
                    specialization_tags=parse_specialization_tags(
                        row.get("specialization_tags")
                    ),
                    ncb_available=normalize_ncb(row.get("ncb_available")),
                    opd_cover=normalize_opd(row.get("opd_cover")),
                    daycare_cover=normalize_tri(row.get("daycare_cover")),
                    maternity_cover=normalize_maternity(row.get("maternity_cover")),
                    wellness_benefit=normalize_wellness(row.get("wellness_benefit")),
                    health_checkup=normalize_tri(row.get("health_checkup")),
                    consumables_cover=normalize_tri(row.get("consumables_cover")),
                    global_cover=normalize_tri(row.get("global_cover")),
                )
            )
    return tuple(policies)


def is_age_eligible(age: int, policy: PolicyRecord) -> bool:
    return policy.min_entry_age_years <= age <= policy.max_entry_age_years


def compute_selected_cover(
    sum_insured_options: tuple[int, ...],
    cover_wanted: int,
) -> int | None:
    qualifying = [option for option in sum_insured_options if option >= cover_wanted]
    if not qualifying:
        return None
    return min(qualifying)


def has_sufficient_cover(sum_insured_options: tuple[int, ...], cover_wanted: int) -> bool:
    if not sum_insured_options:
        return False
    return max(sum_insured_options) >= cover_wanted


def compute_budget_status(
    premium_indicative_annual: int | None,
    budget_annual: int | None,
) -> BudgetStatus:
    if budget_annual is None:
        return "UNKNOWN"
    if premium_indicative_annual is None:
        return "UNKNOWN"
    if premium_indicative_annual <= budget_annual:
        return "WITHIN_BUDGET"
    return "OVER_BUDGET"


def evaluate_policy_eligibility(
    policy: PolicyRecord,
    *,
    age: int,
    cover_wanted: int,
    budget_annual: int | None = None,
    budget_strict: bool = False,
) -> PolicyEligibilityResult:
    budget_status = compute_budget_status(policy.premium_indicative_annual, budget_annual)

    if not is_age_eligible(age, policy):
        return PolicyEligibilityResult(
            policy=policy,
            eligible=False,
            selected_cover=None,
            budget_status=budget_status,
            excluded_reason="age_out_of_range",
        )

    if not is_in_default_ranking_pool(
        catalog_tier=policy.catalog_tier,
        specialization_tags=policy.specialization_tags,
        age=age,
        min_entry_age_years=policy.min_entry_age_years,
        max_entry_age_years=policy.max_entry_age_years,
    ):
        return PolicyEligibilityResult(
            policy=policy,
            eligible=False,
            selected_cover=None,
            budget_status=budget_status,
            excluded_reason="specialized_product",
        )

    if not has_sufficient_cover(policy.sum_insured_options, cover_wanted):
        return PolicyEligibilityResult(
            policy=policy,
            eligible=False,
            selected_cover=None,
            budget_status=budget_status,
            excluded_reason="insufficient_cover",
        )

    selected_cover = compute_selected_cover(policy.sum_insured_options, cover_wanted)
    assert selected_cover is not None

    if budget_status == "OVER_BUDGET":
        return PolicyEligibilityResult(
            policy=policy,
            eligible=False,
            selected_cover=selected_cover,
            budget_status=budget_status,
            excluded_reason="over_budget",
        )

    if budget_status == "UNKNOWN" and budget_strict and budget_annual is not None:
        return PolicyEligibilityResult(
            policy=policy,
            eligible=False,
            selected_cover=selected_cover,
            budget_status=budget_status,
            excluded_reason="premium_unknown_strict",
        )

    return PolicyEligibilityResult(
        policy=policy,
        eligible=True,
        selected_cover=selected_cover,
        budget_status=budget_status,
        excluded_reason=None,
    )


def filter_policies(
    policies: tuple[PolicyRecord, ...] | list[PolicyRecord],
    *,
    age: int,
    cover_wanted: int,
    budget_annual: int | None = None,
    budget_strict: bool = False,
) -> tuple[PolicyEligibilityResult, ...]:
    return tuple(
        evaluate_policy_eligibility(
            policy,
            age=age,
            cover_wanted=cover_wanted,
            budget_annual=budget_annual,
            budget_strict=budget_strict,
        )
        for policy in policies
    )


def eligible_policies(
    policies: tuple[PolicyRecord, ...] | list[PolicyRecord],
    *,
    age: int,
    cover_wanted: int,
    budget_annual: int | None = None,
    budget_strict: bool = False,
) -> tuple[PolicyEligibilityResult, ...]:
    return tuple(
        result
        for result in filter_policies(
            policies,
            age=age,
            cover_wanted=cover_wanted,
            budget_annual=budget_annual,
            budget_strict=budget_strict,
        )
        if result.eligible
    )
