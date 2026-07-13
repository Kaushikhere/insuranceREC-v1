"""Tests for equal policy-fit tie presentation."""

from __future__ import annotations

import unittest

from fastapi.testclient import TestClient

from app.main import app
from app.services.fit_tie_groups import policy_fits_equal
from app.services.hybrid_recommender import recommend_policies


class FitTieGroupsTests(unittest.TestCase):
    def test_policy_fits_equal_within_epsilon(self) -> None:
        self.assertTrue(policy_fits_equal(0.945455, 0.945454))
        self.assertFalse(policy_fits_equal(0.945455, 0.944000))

    def test_default_profile_top_two_equally_suitable(self) -> None:
        result = recommend_policies(age=28, cover_wanted=1_000_000, top_n=3)
        top = result.top
        self.assertEqual(len(top), 3)
        tied = [item for item in top if item.equally_suitable]
        self.assertEqual(len(tied), 2)
        self.assertTrue(all(policy_fits_equal(item.policy_fit, top[0].policy_fit) for item in tied))
        self.assertFalse(top[2].equally_suitable)
        self.assertEqual(tied[0].fit_tier_peer_count, 2)


class FitTieApiTests(unittest.TestCase):
    def setUp(self) -> None:
        self.client = TestClient(app)

    def test_demo_response_uses_standard_ranking_labels(self) -> None:
        response = self.client.post(
            "/api/v1/recommend",
            json={
                "age": 28,
                "cover_wanted": 1_000_000,
                "presentation_mode": "demo",
            },
        )
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertIn("Showing the best", data["meta"]["status_summary"])
        self.assertIsNotNone(data["meta"].get("fit_tie_notice"))
        self.assertGreaterEqual(data["meta"].get("equally_suitable_count", 0), 2)
        self.assertGreaterEqual(len(data["meta"].get("explainability_pipeline", [])), 6)
        self.assertIn(
            data["meta"]["recommendation_confidence"]["level"],
            {"HIGH", "MEDIUM", "LOW"},
        )
        self.assertIsNotNone(data["head_to_head"])
        self.assertEqual(data["top"][0]["rank"], 1)


if __name__ == "__main__":
    unittest.main()
