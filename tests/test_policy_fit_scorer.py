"""Day 4 policy fit scorer — fit vs completeness separate."""

from __future__ import annotations

import unittest
from dataclasses import replace

from app.services.policy_eligibility import (
    PolicyEligibilityResult,
    PolicyRecord,
    eligible_policies,
    load_policies,
)
from app.services.policy_fit_scorer import (
    COMPLETENESS_WARNING_THRESHOLD,
    PolicyFitFeature,
    PolicyFitWeights,
    rank_policies_by_fit,
    score_cover_match,
    score_policy_fit,
    score_premium_fit,
)


def _policy(**overrides) -> PolicyRecord:
    base = PolicyRecord(
        policy_id="test_policy",
        policy_name="Test Policy",
        insurer="Test Insurer",
        product_uin="TESTUIN",
        min_entry_age_years=18,
        max_entry_age_years=65,
        sum_insured_options=(500_000, 1_000_000, 1_500_000),
        co_pay_pct=0,
        room_rent_limit="ACTUALS",
        ped_waiting_years=3,
        initial_waiting_days=30,
        named_ailment_waiting_years=2,
        restoration_benefit="UNLIMITED_RESTORE",
        premium_indicative_annual=None,
        premium_basis=None,
        source_url="https://example.com",
        as_of_date="2026-07-10",
        verified=True,
    )
    return replace(base, **overrides)


def _eligible(policy: PolicyRecord, selected_cover: int = 1_000_000) -> PolicyEligibilityResult:
    return PolicyEligibilityResult(
        policy=policy,
        eligible=True,
        selected_cover=selected_cover,
        budget_status="UNKNOWN",
        excluded_reason=None,
    )


class PolicyFitScorerUnitTests(unittest.TestCase):
    def test_cover_exact_match_scores_higher_than_over_slab(self):
        self.assertEqual(score_cover_match(1_000_000, 1_000_000), 1.0)
        self.assertEqual(score_cover_match(1_500_000, 1_000_000), 0.72)

    def test_named_ailment_waiting_shorter_scores_higher(self):
        weights = PolicyFitWeights(
            cover_match=0.0,
            no_co_pay=0.0,
            ped_waiting=0.0,
            named_ailment_waiting=1.0,
            room_rent=0.0,
            restoration=0.0,
            premium_fit=0.0,
        )
        one_year = score_policy_fit(
            _eligible(_policy(named_ailment_waiting_years=1)),
            cover_wanted=1_000_000,
            weights=weights,
        )
        two_year = score_policy_fit(
            _eligible(_policy(named_ailment_waiting_years=2)),
            cover_wanted=1_000_000,
            weights=weights,
        )
        self.assertGreater(one_year.policy_fit, two_year.policy_fit)

    def test_unknown_premium_skipped_not_treated_as_half(self):
        weights = PolicyFitWeights(premium_fit=1.0, cover_match=0.0, no_co_pay=0.0,
                                   ped_waiting=0.0, named_ailment_waiting=0.0, room_rent=0.0, restoration=0.0)
        policy = _policy(premium_indicative_annual=None)
        result = score_policy_fit(
            _eligible(policy),
            cover_wanted=1_000_000,
            budget_annual=25_000,
            weights=weights,
        )
        self.assertEqual(result.missing_features, (PolicyFitFeature.PREMIUM_FIT,))
        self.assertEqual(result.completeness, 0.0)
        self.assertEqual(result.policy_fit, 0.0)

    def test_known_premium_used_in_fit_denominator(self):
        weights = PolicyFitWeights(premium_fit=1.0, cover_match=0.0, no_co_pay=0.0,
                                   ped_waiting=0.0, named_ailment_waiting=0.0, room_rent=0.0, restoration=0.0)
        policy = _policy(premium_indicative_annual=20_000)
        result = score_policy_fit(
            _eligible(policy),
            cover_wanted=1_000_000,
            budget_annual=25_000,
            weights=weights,
        )
        self.assertEqual(result.completeness, 1.0)
        self.assertGreater(result.policy_fit, 0.0)
        self.assertEqual(score_premium_fit(20_000, 25_000), result.policy_fit)

    def test_limited_data_warning_when_completeness_low(self):
        weights = PolicyFitWeights(premium_fit=1.0, cover_match=0.0, no_co_pay=0.0,
                                   ped_waiting=0.0, named_ailment_waiting=0.0, room_rent=0.0, restoration=0.0)
        policy = _policy(premium_indicative_annual=None, room_rent_limit="UNKNOWN")
        result = score_policy_fit(
            _eligible(policy),
            cover_wanted=1_000_000,
            budget_annual=25_000,
            weights=weights,
        )
        self.assertLess(result.completeness, COMPLETENESS_WARNING_THRESHOLD)
        self.assertIn("LIMITED_DATA", result.warnings)

    def test_co_pay_lowers_fit_vs_zero_co_pay(self):
        weights = PolicyFitWeights(
            cover_match=0.0,
            no_co_pay=1.0,
            ped_waiting=0.0,
            named_ailment_waiting=0.0,
            room_rent=0.0,
            restoration=0.0,
            premium_fit=0.0,
        )
        zero = score_policy_fit(_eligible(_policy(co_pay_pct=0)), cover_wanted=1_000_000, weights=weights)
        copay = score_policy_fit(_eligible(_policy(co_pay_pct=20)), cover_wanted=1_000_000, weights=weights)
        self.assertGreater(zero.policy_fit, copay.policy_fit)

    def test_ped_waiting_shorter_scores_higher(self):
        weights = PolicyFitWeights(
            cover_match=0.0,
            no_co_pay=0.0,
            ped_waiting=1.0,
            named_ailment_waiting=0.0,
            room_rent=0.0,
            restoration=0.0,
            premium_fit=0.0,
        )
        two_year = score_policy_fit(
            _eligible(_policy(ped_waiting_years=2)),
            cover_wanted=1_000_000,
            weights=weights,
        )
        three_year = score_policy_fit(
            _eligible(_policy(ped_waiting_years=3)),
            cover_wanted=1_000_000,
            weights=weights,
        )
        self.assertGreater(two_year.policy_fit, three_year.policy_fit)


class PolicyFitScorerIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.policies = load_policies()

    def test_ranks_all_eligible_policies_with_breakdown(self):
        eligible = eligible_policies(self.policies, age=35, cover_wanted=1_000_000)
        ranked = rank_policies_by_fit(eligible, cover_wanted=1_000_000)
        self.assertGreaterEqual(len(ranked), 25)
        fits = [r.policy_fit for r in ranked]
        self.assertEqual(fits, sorted(fits, reverse=True))
        for result in ranked:
            self.assertGreaterEqual(len(result.feature_breakdown), 1)
            self.assertGreaterEqual(result.completeness, 0.0)
            self.assertLessEqual(result.completeness, 1.0)

    def test_over_slab_cover_wanted_12l_changes_cover_match_scores(self):
        eligible = eligible_policies(self.policies, age=35, cover_wanted=1_200_000)
        ranked = rank_policies_by_fit(eligible, cover_wanted=1_200_000)
        care = next(r for r in ranked if r.policy.policy_id == "care_supreme")
        cover_feature = next(
            f for f in care.feature_breakdown if f.feature == PolicyFitFeature.COVER_MATCH
        )
        self.assertTrue(cover_feature.known)
        self.assertEqual(cover_feature.score, 0.8)
        self.assertEqual(care.selected_cover, 1_500_000)

    def test_default_weights_exclude_premium_fit_from_completeness_denominator(self):
        eligible = eligible_policies(self.policies, age=35, cover_wanted=1_000_000)
        ranked = rank_policies_by_fit(
            eligible,
            cover_wanted=1_000_000,
            budget_annual=30_000,
        )
        for result in ranked:
            self.assertEqual(result.completeness, 1.0)
            self.assertNotIn("LIMITED_DATA", result.warnings)


if __name__ == "__main__":
    unittest.main()
