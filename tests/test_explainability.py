"""Explainability pipeline and confidence presentation tests."""

from __future__ import annotations

import unittest

from app.schemas.recommendation import ExperienceAspectViewModel, PolicyRecommendationView, PolicySummary
from app.services.explainability import (
    build_explainability_pipeline,
    build_recommendation_confidence,
)
from app.services.recommendation_presenter import build_policy_comparison


def _item(
    *,
    policy_id: str,
    name: str,
    fit: float,
    exp: float = 0.1,
    equally: bool = False,
) -> PolicyRecommendationView:
    return PolicyRecommendationView(
        rank=1,
        policy=PolicySummary(
            policy_id=policy_id,
            policy_name=name,
            insurer="Care Health Insurance",
            co_pay_pct=0,
            ped_waiting_years=3,
            room_rent_limit="ANY_ROOM",
            restoration_benefit="UNLIMITED_AUTOMATIC_RECHARGE",
            source_url="https://example.com",
        ),
        selected_cover=1_000_000,
        policy_fit=fit,
        completeness=1.0,
        budget_status="UNKNOWN",
        experience_score=exp,
        experience_scope="insurer",
        experience=[
            ExperienceAspectViewModel(
                aspect="claims",
                aspect_label="Claims",
                score=0.2,
                evidence_count=80,
                sparse=False,
                used_in_tiebreak=True,
            ),
            ExperienceAspectViewModel(
                aspect="customer_support",
                aspect_label="Customer Support",
                score=0.15,
                evidence_count=70,
                sparse=False,
                used_in_tiebreak=True,
            ),
        ],
        feature_breakdown=[],
        reasons=[],
        warnings=[],
        ranking_confidence="HIGH",
        tie_break_applied=False,
        equally_suitable=equally,
    )


class ExplainabilityTests(unittest.TestCase):
    def test_pipeline_has_six_steps(self):
        steps = build_explainability_pipeline(
            age=28,
            cover_wanted=1_000_000,
            eligible_count=14,
            excluded_count=1,
            excluded_reasons=["insufficient_cover"],
            tie_break_applied=True,
            top_n=3,
        )
        self.assertEqual(len(steps), 6)
        self.assertEqual(steps[0].key, "profile")
        self.assertIn("excluded", steps[2].detail.lower())

    def test_high_confidence_when_clear_leader(self):
        top = [_item(policy_id="care_supreme", name="Care Supreme", fit=0.95)]
        conf = build_recommendation_confidence(
            profile_ranking_confidence="HIGH",
            top=top,
            tie_break_applied=False,
        )
        self.assertEqual(conf.level, "HIGH")

    def test_medium_confidence_when_peers_tied(self):
        top = [
            _item(policy_id="a", name="A", fit=0.945, equally=True),
            _item(policy_id="b", name="B", fit=0.945, equally=True),
        ]
        conf = build_recommendation_confidence(
            profile_ranking_confidence="HIGH",
            top=top,
            tie_break_applied=False,
        )
        self.assertEqual(conf.level, "MEDIUM")
        self.assertIn("2 policies", conf.reason)

    def test_comparison_includes_recommendation_summary(self):
        a = _item(policy_id="care_supreme", name="Care Supreme", fit=0.95, exp=0.2)
        b = _item(policy_id="niva", name="Niva Platinum+", fit=0.91, exp=0.1)
        comparison = build_policy_comparison(a, b)
        self.assertIn("Our recommendation", comparison.recommendation_summary)
        self.assertEqual(comparison.winner_policy_id, "care_supreme")
        labels = {row["label"] for row in comparison.rows}
        self.assertIn("Restoration", labels)
        self.assertIn("Claims experience", labels)


if __name__ == "__main__":
    unittest.main()
