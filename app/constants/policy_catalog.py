"""Policy catalog tiers — core vs specialized products (v2 Phase 1c)."""

from __future__ import annotations

from typing import Literal

CatalogTier = Literal["core", "specialized"]

# Tags for specialized products (comma-separated in CSV).
SPECIALIZATION_YOUNG = "young"
SPECIALIZATION_SENIOR = "senior"
SPECIALIZATION_PED_FOCUS = "ped_focus"
SPECIALIZATION_CARDIAC = "cardiac"
SPECIALIZATION_DIABETES = "diabetes"
SPECIALIZATION_WOMEN = "women"
SPECIALIZATION_TOP_UP = "top_up"
SPECIALIZATION_CRITICAL_ILLNESS = "critical_illness"
SPECIALIZATION_STANDARDIZED = "standardized"
SPECIALIZATION_HOSPITAL_CASH = "hospital_cash"
SPECIALIZATION_ACCIDENT_COMBO = "accident_combo"

AGE_GATED_SPECIALIZATIONS = frozenset({SPECIALIZATION_YOUNG, SPECIALIZATION_SENIOR})


def parse_specialization_tags(raw: str | None) -> tuple[str, ...]:
    if not raw or not str(raw).strip():
        return ()
    return tuple(part.strip() for part in str(raw).split("|") if part.strip())


def parse_catalog_tier(raw: str | None) -> CatalogTier:
    value = (raw or "core").strip().lower()
    if value == "specialized":
        return "specialized"
    return "core"


def is_in_default_ranking_pool(
    *,
    catalog_tier: CatalogTier,
    specialization_tags: tuple[str, ...],
    age: int,
    min_entry_age_years: int,
    max_entry_age_years: int,
) -> bool:
    """
    Default /api/v1/recommend pool:
      - all core products
      - young/senior specialized when age matches their entry band
      - other specialized (PED, cardiac, top-up, etc.) excluded unless API flags added later
    """
    if catalog_tier == "core":
        return True
    tags = set(specialization_tags)
    if SPECIALIZATION_YOUNG in tags and age <= max_entry_age_years:
        return True
    if SPECIALIZATION_SENIOR in tags and age >= min_entry_age_years:
        return True
    return False
