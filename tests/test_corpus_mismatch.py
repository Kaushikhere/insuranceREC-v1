"""Corpus mismatch exclusions for experience tie-break."""

from __future__ import annotations

import unittest

from app.constants.canonical_aspects import CanonicalAspect
from app.constants.corpus_mismatch import (
    CORPUS_MISMATCH_CELLS,
    CORPUS_MISMATCH_NOTICE,
    is_corpus_mismatch,
)


class CorpusMismatchTests(unittest.TestCase):
    def test_niva_claims_and_support_flagged(self) -> None:
        self.assertTrue(is_corpus_mismatch("Niva Bupa Health", CanonicalAspect.CLAIMS))
        self.assertTrue(
            is_corpus_mismatch("Niva Bupa Health", CanonicalAspect.CUSTOMER_SUPPORT)
        )
        self.assertFalse(is_corpus_mismatch("HDFC ERGO Health", CanonicalAspect.CLAIMS))

    def test_notice_is_non_empty(self) -> None:
        self.assertIn("Niva Bupa", CORPUS_MISMATCH_NOTICE)
        self.assertEqual(len(CORPUS_MISMATCH_CELLS), 2)


if __name__ == "__main__":
    unittest.main()
