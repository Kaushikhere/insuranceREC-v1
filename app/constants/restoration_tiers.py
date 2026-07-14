"""Map restoration_benefit codes to differentiated fit scores (Phase 1b)."""

from __future__ import annotations

# Higher score = stronger restoration for hospital indemnity products.
# None = not applicable to standard hospital restore scoring (top-up, CI, cash).
RESTORATION_FIT_SCORES: dict[str, float | None] = {
    "UNLIMITED_AUTOMATIC_RECHARGE": 1.0,
    "UNLIMITED_RESTORE": 0.95,
    "UNLIMITED_RESET": 0.93,
    "UNLIMITED_RESTORE_100PCT": 0.92,
    "REASSURE_PLUS_UNLIMITED": 0.9,
    "REASSURE_STYLE_RESTORE": 0.78,
    "AUTOMATIC_RECHARGE": 0.72,
    "RESTORE_AVAILABLE": 0.65,
    "RESTORE_ONCE_100PCT": 0.58,
    "RESTORE_ONCE_OR_ADDON": 0.55,
    "RECHARGE": 0.5,
    "TOP_UP_DEDUCTIBLE": None,
    "LUMP_SUM_CI": None,
    "ACCIDENT_BENEFIT": None,
    "DAILY_CASH": None,
    "UNKNOWN": None,
}


def restoration_fit_score(restoration_benefit: str) -> float | None:
    normalized = restoration_benefit.strip().upper()
    if not normalized:
        return None
    if normalized in RESTORATION_FIT_SCORES:
        return RESTORATION_FIT_SCORES[normalized]
    if "UNLIMITED" in normalized and "REASSURE" in normalized:
        return 0.9
    if "UNLIMITED" in normalized:
        return 0.94
    if "ONCE" in normalized or "LIMITED" in normalized:
        return 0.58
    if "RECHARGE" in normalized or "RESTORE" in normalized:
        return 0.7
    return 0.6
