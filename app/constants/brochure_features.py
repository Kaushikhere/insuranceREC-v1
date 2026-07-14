"""Normalized brochure feature tiers for policy-fit v2 (Phase 1b)."""

from __future__ import annotations

from typing import Literal

NcbTier = Literal["YES", "LIMITED", "NO", "UNKNOWN"]
OpdTier = Literal["NONE", "BASIC", "ENHANCED", "UNKNOWN"]
MaternityTier = Literal["NONE", "WAITING", "INCLUDED", "UNKNOWN"]
WellnessTier = Literal["NONE", "BASIC", "ENHANCED", "UNKNOWN"]
TriState = Literal["YES", "NO", "UNKNOWN"]

BROCHURE_V2_COLUMNS: tuple[str, ...] = (
    "ncb_available",
    "opd_cover",
    "daycare_cover",
    "maternity_cover",
    "wellness_benefit",
    "health_checkup",
    "consumables_cover",
    "global_cover",
    "brochure_v2_notes",
)

VALID_NCB = frozenset({"YES", "LIMITED", "NO", "UNKNOWN"})
VALID_OPD = frozenset({"NONE", "BASIC", "ENHANCED", "UNKNOWN"})
VALID_MATERNITY = frozenset({"NONE", "WAITING", "INCLUDED", "UNKNOWN"})
VALID_WELLNESS = frozenset({"NONE", "BASIC", "ENHANCED", "UNKNOWN"})
VALID_TRI = frozenset({"YES", "NO", "UNKNOWN"})


def normalize_ncb(raw: str | None) -> NcbTier:
    value = (raw or "UNKNOWN").strip().upper()
    return value if value in VALID_NCB else "UNKNOWN"  # type: ignore[return-value]


def normalize_opd(raw: str | None) -> OpdTier:
    value = (raw or "UNKNOWN").strip().upper()
    return value if value in VALID_OPD else "UNKNOWN"  # type: ignore[return-value]


def normalize_maternity(raw: str | None) -> MaternityTier:
    value = (raw or "UNKNOWN").strip().upper()
    return value if value in VALID_MATERNITY else "UNKNOWN"  # type: ignore[return-value]


def normalize_wellness(raw: str | None) -> WellnessTier:
    value = (raw or "UNKNOWN").strip().upper()
    return value if value in VALID_WELLNESS else "UNKNOWN"  # type: ignore[return-value]


def normalize_tri(raw: str | None) -> TriState:
    value = (raw or "UNKNOWN").strip().upper()
    return value if value in VALID_TRI else "UNKNOWN"  # type: ignore[return-value]
