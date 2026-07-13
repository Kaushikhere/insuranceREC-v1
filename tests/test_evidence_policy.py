"""Evidence policy — sparse aspect warnings and confidence."""

from __future__ import annotations

import unittest

from app.constants.canonical_aspects import CanonicalAspect
from app.services.evidence_policy import (
    build_aspect_evidence_summaries,
    profile_ranking_confidence,
    profile_weight_warnings,
    summaries_by_aspect,
)


class EvidencePolicyTests(unittest.TestCase):
    def test_hospital_network_mostly_sparse_not_global(self):
        """v3 baseline: Star Health hospital n=6 — aspect tie-break usable, 4/5 insurers still sparse."""
        by_aspect = summaries_by_aspect()
        hospital = by_aspect[CanonicalAspect.HOSPITAL_NETWORK]
        self.assertFalse(hospital.globally_sparse)
        self.assertTrue(hospital.tiebreak_usable)
        self.assertEqual(hospital.max_n, 6)
        self.assertGreaterEqual(hospital.sparse_cell_count, 4)

    def test_claims_tiebreak_usable(self):
        by_aspect = summaries_by_aspect()
        claims = by_aspect[CanonicalAspect.CLAIMS]
        self.assertFalse(claims.globally_sparse)
        self.assertTrue(claims.tiebreak_usable)

    def test_hospital_heavy_weight_no_sparse_warning_when_tiebreak_usable(self):
        weights = {a: 0.0 for a in CanonicalAspect}
        weights[CanonicalAspect.HOSPITAL_NETWORK] = 5.0
        warnings = profile_weight_warnings(weights)
        self.assertFalse(any("Hospital Network" in w for w in warnings))

    def test_hospital_only_weights_high_confidence_when_tiebreak_usable(self):
        weights = {a: 0.0 for a in CanonicalAspect}
        weights[CanonicalAspect.HOSPITAL_NETWORK] = 5.0
        self.assertEqual(profile_ranking_confidence(weights), "HIGH")

    def test_v3_baseline_all_aspects_tiebreak_usable(self):
        """v3 corpus: every aspect has at least one insurer with n>5."""
        summaries = build_aspect_evidence_summaries()
        for summary in summaries:
            self.assertTrue(
                summary.tiebreak_usable,
                f"{summary.aspect.value} max_n={summary.max_n}",
            )

    def test_balanced_weights_high_confidence(self):
        weights = {a: 1.0 for a in CanonicalAspect}
        self.assertEqual(profile_ranking_confidence(weights), "HIGH")

    def test_evidence_summaries_count(self):
        summaries = build_aspect_evidence_summaries()
        self.assertEqual(len(summaries), 6)


if __name__ == "__main__":
    unittest.main()
