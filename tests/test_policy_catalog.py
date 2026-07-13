"""v2 Phase 1c — core vs specialized catalog tiers."""

from __future__ import annotations

import unittest

from app.constants.policy_catalog import is_in_default_ranking_pool, parse_catalog_tier
from app.services.policy_eligibility import filter_policies, load_policies


class PolicyCatalogTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.policies = load_policies()

    def test_catalog_loads_at_least_forty_five_policies(self) -> None:
        self.assertGreaterEqual(len(self.policies), 45)

    def test_core_and_specialized_tiers_present(self) -> None:
        tiers = {p.catalog_tier for p in self.policies}
        self.assertIn("core", tiers)
        self.assertIn("specialized", tiers)

    def test_care_freedom_excluded_as_specialized_ped_focus(self) -> None:
        freedom = next(p for p in self.policies if p.policy_id == "care_freedom")
        self.assertEqual(freedom.catalog_tier, "specialized")
        self.assertIn("ped_focus", freedom.specialization_tags)
        result = next(
            r for r in filter_policies(self.policies, age=28, cover_wanted=500_000)
            if r.policy.policy_id == "care_freedom"
        )
        self.assertFalse(result.eligible)
        self.assertEqual(result.excluded_reason, "specialized_product")

    def test_young_star_in_pool_for_young_applicant(self) -> None:
        self.assertTrue(
            is_in_default_ranking_pool(
                catalog_tier="specialized",
                specialization_tags=("young",),
                age=28,
                min_entry_age_years=18,
                max_entry_age_years=40,
            )
        )

    def test_diabetes_plan_not_in_default_pool(self) -> None:
        diabetes = next(p for p in self.policies if p.policy_id == "star_diabetes_safe")
        self.assertEqual(diabetes.catalog_tier, "specialized")
        result = next(
            r for r in filter_policies(self.policies, age=35, cover_wanted=1_000_000)
            if r.policy.policy_id == "star_diabetes_safe"
        )
        self.assertEqual(result.excluded_reason, "specialized_product")


if __name__ == "__main__":
    unittest.main()
