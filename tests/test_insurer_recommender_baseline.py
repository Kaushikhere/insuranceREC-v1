"""Phase 2A baseline recommender — pure weighted sum + Day 1 warnings."""

from __future__ import annotations

import unittest

from app.constants.canonical_aspects import CanonicalAspect
from app.services.insurer_recommender import (
    SPARSE_MAX_N,
    evidence_strength,
    load_insurer_aspect_matrix,
    rank_insurers,
    recommend_insurers,
)


class InsurerRecommenderBaselineTests(unittest.TestCase):
    def test_matrix_has_five_insurers_six_aspects(self):
        matrix = load_insurer_aspect_matrix()
        self.assertEqual(len(matrix), 5)
        for cells in matrix.values():
            self.assertEqual(len(cells), 6)

    def test_balanced_persona_returns_five_ranked_insurers(self):
        weights = {a: 1 for a in CanonicalAspect}
        result = rank_insurers(weights, persona_name="balanced")
        self.assertEqual(len(result.rankings), 5)
        scores = [r.total_score for r in result.rankings]
        self.assertEqual(scores, sorted(scores, reverse=True))

    def test_weights_normalize_to_one(self):
        weights = {a: (5 if a == CanonicalAspect.CLAIMS else 1) for a in CanonicalAspect}
        result = rank_insurers(weights)
        self.assertAlmostEqual(sum(result.weights.values()), 1.0, places=6)

    def test_hospital_heavy_uses_all_aspects_including_sparse(self):
        weights = {
            a: (5 if a == CanonicalAspect.HOSPITAL_NETWORK else 1)
            for a in CanonicalAspect
        }
        result = rank_insurers(weights, persona_name="hospital")
        icici = next(r for r in result.rankings if r.insurer == "ICICI Lombard Health")
        hospital = next(
            c for c in icici.aspect_breakdown if c.aspect == CanonicalAspect.HOSPITAL_NETWORK
        )
        self.assertEqual(hospital.evidence_count, 1)

    def test_recommend_insurers_returns_top_three(self):
        weights = {a: 1 for a in CanonicalAspect}
        result = recommend_insurers(weights, persona_name="balanced")
        self.assertEqual(len(result.top3), 3)
        self.assertEqual(len(result.rankings), 5)
        self.assertEqual(result.top3, result.rankings[:3])

    def test_evidence_strength_sparse_at_five_or_less(self):
        self.assertEqual(evidence_strength(5), "SPARSE")
        self.assertEqual(evidence_strength(6), "OK")

    def test_hospital_heavy_warns_winner_sparse_hospital(self):
        weights = {
            a: (5 if a == CanonicalAspect.HOSPITAL_NETWORK else 1)
            for a in CanonicalAspect
        }
        result = recommend_insurers(weights, persona_name="hospital_heavy")
        winner = result.top3[0]
        self.assertEqual(winner.insurer, "Niva Bupa Health")

        hospital_warnings = [
            w
            for w in result.warnings
            if w.aspect == CanonicalAspect.HOSPITAL_NETWORK and w.insurer == winner.insurer
        ]
        self.assertEqual(len(hospital_warnings), 1)
        self.assertEqual(hospital_warnings[0].evidence_count, 4)
        self.assertLessEqual(hospital_warnings[0].evidence_count, SPARSE_MAX_N)

    def test_warnings_do_not_change_ranking(self):
        weights = {a: 1 for a in CanonicalAspect}
        base = rank_insurers(weights)
        rec = recommend_insurers(weights)
        self.assertEqual(
            [r.insurer for r in base.rankings],
            [r.insurer for r in rec.rankings],
        )
        self.assertEqual(
            [r.total_score for r in base.rankings],
            [r.total_score for r in rec.rankings],
        )


if __name__ == "__main__":
    unittest.main()
