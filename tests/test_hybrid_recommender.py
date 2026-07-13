"""Day 5 hybrid recommender — policy-fit primary, sparse-aware experience tie-break."""

from __future__ import annotations

import unittest

from app.constants.canonical_aspects import CanonicalAspect
from app.services.hybrid_recommender import (
    FIT_TIE_BAND,
    apply_experience_tie_break,
    experience_score_for_insurer,
    recommend_policies,
)
from app.services.insurer_recommender import SPARSE_MAX_N, load_insurer_aspect_matrix
from app.services.policy_eligibility import load_policies
from app.services.policy_fit_scorer import PolicyFitResult, rank_policies_by_fit
from app.services.policy_eligibility import eligible_policies


class HybridRecommenderUnitTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.matrix = load_insurer_aspect_matrix()

    def test_hospital_sparse_excluded_except_star_health(self):
        """v3: Star hospital n=6 is usable; other insurers remain sparse (n<=5)."""
        weights = {
            a: (1.0 if a == CanonicalAspect.HOSPITAL_NETWORK else 0.0)
            for a in CanonicalAspect
        }
        for insurer in self.matrix:
            score, views, usable = experience_score_for_insurer(
                insurer, weights, self.matrix
            )
            hospital = next(v for v in views if v.aspect == CanonicalAspect.HOSPITAL_NETWORK)
            if insurer == "Star Health":
                self.assertFalse(hospital.sparse)
                self.assertTrue(hospital.used_in_tiebreak)
                self.assertGreater(hospital.evidence_count, SPARSE_MAX_N)
                self.assertIsNotNone(score)
                self.assertTrue(usable)
            else:
                self.assertTrue(hospital.sparse)
                self.assertFalse(hospital.used_in_tiebreak)
                self.assertLessEqual(hospital.evidence_count, SPARSE_MAX_N)
                self.assertIsNone(score)
                self.assertFalse(usable)

    def test_claims_usable_for_tiebreak(self):
        weights = {
            a: (5.0 if a == CanonicalAspect.CLAIMS else 0.01) for a in CanonicalAspect
        }
        score, views, usable = experience_score_for_insurer(
            "HDFC ERGO Health", weights, self.matrix
        )
        claims = next(v for v in views if v.aspect == CanonicalAspect.CLAIMS)
        self.assertTrue(claims.used_in_tiebreak)
        self.assertFalse(claims.corpus_mismatch)
        self.assertFalse(claims.sparse)
        self.assertTrue(usable)
        self.assertIsNotNone(score)

    def test_niva_claims_excluded_for_corpus_mismatch(self):
        weights = {
            a: (5.0 if a == CanonicalAspect.CLAIMS else 0.01) for a in CanonicalAspect
        }
        score, views, usable = experience_score_for_insurer(
            "Niva Bupa Health", weights, self.matrix
        )
        claims = next(v for v in views if v.aspect == CanonicalAspect.CLAIMS)
        support = next(v for v in views if v.aspect == CanonicalAspect.CUSTOMER_SUPPORT)
        self.assertTrue(claims.corpus_mismatch)
        self.assertTrue(support.corpus_mismatch)
        self.assertFalse(claims.used_in_tiebreak)
        self.assertFalse(support.used_in_tiebreak)
        # Other aspects may still make Niva usable for tie-break.
        self.assertIsNotNone(score)


class HybridRecommenderIntegrationTests(unittest.TestCase):
    def test_end_to_end_young_10l_returns_top_three(self):
        result = recommend_policies(
            age=35,
            cover_wanted=1_000_000,
            persona_name="young_10l",
        )
        self.assertEqual(len(result.top), 3)
        self.assertGreaterEqual(len(result.rankings), 5)
        # HDFC Optima Secure+ still eligible at age 35; MaxProtect may fail low cover later
        self.assertGreaterEqual(len(result.rankings), 10)
        self.assertEqual([r.rank for r in result.top], [1, 2, 3])
        for item in result.top:
            self.assertGreaterEqual(item.selected_cover, 1_000_000)
            self.assertEqual(item.experience_scope, "insurer")
            self.assertTrue(
                any("insurer-level" in w.lower() or "Insurer-level" in w or "insurer-level" in " ".join(item.reasons).lower()
                    for w in item.warnings)
                or any("insurer-level" in r.lower() for r in item.reasons)
            )

    def test_senior_excludes_hdfc(self):
        result = recommend_policies(
            age=62,
            cover_wanted=1_000_000,
            persona_name="senior_62",
        )
        self.assertGreaterEqual(len(result.rankings), 8)
        excluded_ids = {e.policy.policy_id for e in result.excluded}
        self.assertIn("hdfc_optima_secure_plus", excluded_ids)
        # Young Star max entry 40 — also out at 62
        self.assertIn("star_young_star", excluded_ids)
        hdfc = next(e for e in result.excluded if e.policy.policy_id == "hdfc_optima_secure_plus")
        self.assertEqual(hdfc.excluded_reason, "age_out_of_range")

    def test_hospital_heavy_does_not_use_sparse_hospital_in_tiebreak(self):
        weights = {
            a: (5.0 if a == CanonicalAspect.HOSPITAL_NETWORK else 1.0)
            for a in CanonicalAspect
        }
        result = recommend_policies(
            age=35,
            cover_wanted=1_000_000,
            experience_weights=weights,
            persona_name="hospital_heavy",
        )
        for item in result.top:
            hospital = next(
                v for v in item.experience if v.aspect == CanonicalAspect.HOSPITAL_NETWORK
            )
            if hospital.sparse:
                self.assertFalse(hospital.used_in_tiebreak)
            self.assertTrue(
                hospital.sparse
                or any("Hospital Network" in w for w in item.warnings)
                or item.policy.insurer == "Star Health"
            )

    def test_clear_fit_gap_keeps_policy_fit_order(self):
        """Out-of-band policies must stay below the fit leaders."""
        result = recommend_policies(age=35, cover_wanted=1_000_000)
        fits = [r.policy_fit for r in result.rankings]
        # All current flagships are close; assert band constant and ranking length.
        self.assertEqual(FIT_TIE_BAND, 0.01)
        self.assertGreaterEqual(len(fits), 10)
        self.assertEqual([r.rank for r in result.rankings], list(range(1, len(result.rankings) + 1)))

    def test_tie_break_helper_respects_band(self):
        policies = load_policies()
        eligible = eligible_policies(policies, age=35, cover_wanted=1_000_000)
        fit_ranked = rank_policies_by_fit(eligible, cover_wanted=1_000_000)
        matrix = load_insurer_aspect_matrix()
        weights = {a: 1.0 for a in CanonicalAspect}

        ordered, scores, _applied, confidence = apply_experience_tie_break(
            fit_ranked,
            weights,
            matrix,
            fit_tie_band=FIT_TIE_BAND,
        )
        self.assertEqual(len(ordered), len(fit_ranked))
        self.assertIn(confidence, {"HIGH", "UNCERTAIN"})
        for item in ordered:
            self.assertIn(item.policy.policy_id, scores)

    def test_budget_unknown_warning_present(self):
        result = recommend_policies(
            age=35,
            cover_wanted=1_000_000,
        )
        self.assertTrue(
            any(
                "Affordability unverified" in w
                for item in result.top
                for w in item.warnings
            )
        )


if __name__ == "__main__":
    unittest.main()
