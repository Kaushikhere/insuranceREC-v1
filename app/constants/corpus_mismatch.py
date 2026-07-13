"""Insurer×aspect cells excluded from experience tie-break (external validation mismatch)."""

from __future__ import annotations

from app.constants.canonical_aspects import CanonicalAspect

# Documented in docs/validation/EXTERNAL_VALIDATION_RESULTS.md (Niva Claims + Support).
CORPUS_MISMATCH_CELLS: frozenset[tuple[str, CanonicalAspect]] = frozenset(
    {
        ("Niva Bupa Health", CanonicalAspect.CLAIMS),
        ("Niva Bupa Health", CanonicalAspect.CUSTOMER_SUPPORT),
    }
)

CORPUS_MISMATCH_NOTICE = (
    "Niva Bupa claims/support scores may be optimistic vs public forums; "
    "those review cells are excluded from ranking tie-break."
)


def is_corpus_mismatch(insurer: str, aspect: CanonicalAspect) -> bool:
    return (insurer, aspect) in CORPUS_MISMATCH_CELLS
