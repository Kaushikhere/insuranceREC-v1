"""Day 3 policy eligibility — age, cover slab, budget gates."""

from __future__ import annotations

import unittest
from dataclasses import replace

from app.services.policy_eligibility import (
    PolicyRecord,
    compute_budget_status,
    compute_selected_cover,
    eligible_policies,
    evaluate_policy_eligibility,
    filter_policies,
    load_policies,
)


def _sample_policy(**overrides) -> PolicyRecord:
    base = PolicyRecord(
        policy_id="test_policy",
        policy_name="Test Policy",
        insurer="Test Insurer",
        product_uin="TESTUIN",
        min_entry_age_years=18,
        max_entry_age_years=65,
        sum_insured_options=(500_000, 1_000_000, 1_500_000, 2_500_000),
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


class PolicyEligibilityUnitTests(unittest.TestCase):
    def test_selected_cover_picks_smallest_slab_at_or_above_wanted(self):
        options = (500_000, 1_000_000, 1_500_000, 2_500_000)
        self.assertEqual(compute_selected_cover(options, 1_000_000), 1_000_000)
        self.assertEqual(compute_selected_cover(options, 1_200_000), 1_500_000)
        self.assertIsNone(compute_selected_cover((500_000, 700_000), 1_000_000))

    def test_budget_status_without_user_budget_is_unknown(self):
        self.assertEqual(compute_budget_status(20_000, None), "UNKNOWN")
        self.assertEqual(compute_budget_status(None, None), "UNKNOWN")

    def test_budget_status_with_known_premium(self):
        self.assertEqual(compute_budget_status(18_000, 20_000), "WITHIN_BUDGET")
        self.assertEqual(compute_budget_status(25_000, 20_000), "OVER_BUDGET")
        self.assertEqual(compute_budget_status(None, 20_000), "UNKNOWN")

    def test_over_budget_excludes_even_when_cover_matches(self):
        policy = _sample_policy(premium_indicative_annual=30_000)
        result = evaluate_policy_eligibility(
            policy, age=30, cover_wanted=1_000_000, budget_annual=25_000
        )
        self.assertFalse(result.eligible)
        self.assertEqual(result.excluded_reason, "over_budget")
        self.assertEqual(result.selected_cover, 1_000_000)
        self.assertEqual(result.budget_status, "OVER_BUDGET")

    def test_unknown_premium_stays_eligible_by_default(self):
        policy = _sample_policy(premium_indicative_annual=None)
        result = evaluate_policy_eligibility(
            policy, age=30, cover_wanted=1_000_000, budget_annual=25_000
        )
        self.assertTrue(result.eligible)
        self.assertEqual(result.budget_status, "UNKNOWN")
        self.assertIsNone(result.excluded_reason)

    def test_unknown_premium_excluded_when_budget_strict(self):
        policy = _sample_policy(premium_indicative_annual=None)
        result = evaluate_policy_eligibility(
            policy,
            age=30,
            cover_wanted=1_000_000,
            budget_annual=25_000,
            budget_strict=True,
        )
        self.assertFalse(result.eligible)
        self.assertEqual(result.excluded_reason, "premium_unknown_strict")

    def test_age_out_of_range_excludes(self):
        policy = _sample_policy(max_entry_age_years=60)
        result = evaluate_policy_eligibility(policy, age=62, cover_wanted=500_000)
        self.assertFalse(result.eligible)
        self.assertEqual(result.excluded_reason, "age_out_of_range")

    def test_insufficient_cover_excludes(self):
        policy = _sample_policy(sum_insured_options=(500_000, 700_000))
        result = evaluate_policy_eligibility(policy, age=30, cover_wanted=1_000_000)
        self.assertFalse(result.eligible)
        self.assertEqual(result.excluded_reason, "insufficient_cover")


class PolicyEligibilityIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.policies = load_policies()

    def test_loads_expanded_v2_catalog(self):
        self.assertGreaterEqual(len(self.policies), 45)
        core = sum(1 for p in self.policies if p.catalog_tier == "core")
        self.assertGreaterEqual(core, 25)

    def test_at_least_five_policies_per_insurer(self):
        from collections import Counter

        counts = Counter(p.insurer for p in self.policies)
        self.assertEqual(len(counts), 5)
        for insurer, n in counts.items():
            self.assertGreaterEqual(n, 5, msg=insurer)

    def test_profile_young_10l_cover_core_pool_without_budget(self):
        results = eligible_policies(self.policies, age=35, cover_wanted=1_000_000)
        self.assertGreaterEqual(len(results), 25)
        self.assertLessEqual(len(results), 35)
        for result in results:
            self.assertGreaterEqual(result.selected_cover or 0, 1_000_000)
            self.assertEqual(result.budget_status, "UNKNOWN")

    def test_profile_12l_cover_selects_15l_slab_for_care(self):
        results = filter_policies(self.policies, age=35, cover_wanted=1_200_000)
        care = next(r for r in results if r.policy.policy_id == "care_supreme")
        self.assertTrue(care.eligible)
        self.assertEqual(care.selected_cover, 1_500_000)
        freedom = next(r for r in results if r.policy.policy_id == "care_freedom")
        self.assertFalse(freedom.eligible)
        self.assertEqual(freedom.excluded_reason, "specialized_product")

    def test_profile_senior_excludes_hdfc_plus_and_young_star(self):
        results = filter_policies(self.policies, age=62, cover_wanted=1_000_000)
        hdfc = next(r for r in results if r.policy.policy_id == "hdfc_optima_secure_plus")
        self.assertFalse(hdfc.eligible)
        self.assertEqual(hdfc.excluded_reason, "age_out_of_range")
        young = next(r for r in results if r.policy.policy_id == "star_young_star")
        self.assertFalse(young.eligible)
        eligible = eligible_policies(self.policies, age=62, cover_wanted=1_000_000)
        self.assertGreaterEqual(len(eligible), 25)

    def test_profile_15l_cover_two_user_profiles_gate(self):
        profile_a = eligible_policies(self.policies, age=28, cover_wanted=1_500_000)
        profile_b = eligible_policies(
            self.policies, age=45, cover_wanted=1_500_000, budget_annual=30_000
        )
        # Care Freedom is specialized (not cover-gated); Young Star out at age 45
        self.assertEqual(len(profile_a), 31)
        self.assertEqual(len(profile_b), 30)
        for result in profile_a + profile_b:
            self.assertGreaterEqual(result.selected_cover or 0, 1_500_000)


if __name__ == "__main__":
    unittest.main()
