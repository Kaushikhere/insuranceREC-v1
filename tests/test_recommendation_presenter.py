"""Presentation layer unit tests."""

from __future__ import annotations

import unittest

from app.schemas.recommendation import (
    ExperienceAspectViewModel,
    PolicyRecommendationView,
    PolicySummary,
)
from app.services.recommendation_presenter import (
    build_head_to_head,
    build_policy_display,
    humanize_room_rent,
    sentiment_label,
)


def _sample_item(
    *,
    policy_id: str,
    name: str,
    insurer: str,
    fit: float,
    exp: float,
    room: str = "ACTUALS_NO_SUBLIMIT",
) -> PolicyRecommendationView:
    return PolicyRecommendationView(
        rank=1,
        policy=PolicySummary(
            policy_id=policy_id,
            policy_name=name,
            insurer=insurer,
            co_pay_pct=0,
            ped_waiting_years=3,
            room_rent_limit=room,
            restoration_benefit="UNLIMITED",
            source_url="https://example.com/brochure",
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
                score=0.15,
                evidence_count=86,
                sparse=False,
                used_in_tiebreak=True,
            )
        ],
        feature_breakdown=[],
        reasons=["technical reason"],
        warnings=["Experience scores are insurer-level proxies"],
        ranking_confidence="HIGH",
        tie_break_applied=True,
    )


class PresentationTests(unittest.TestCase):
    def test_humanize_room_rent(self):
        self.assertEqual(humanize_room_rent("ACTUALS_NO_SUBLIMIT"), "No room-rent limit")

    def test_sentiment_label_buckets(self):
        self.assertEqual(sentiment_label(0.2), "Positive")
        self.assertEqual(sentiment_label(-0.3), "Negative")
        self.assertEqual(sentiment_label(0.0), "Mixed")

    def test_demo_display_hides_codes(self):
        item = _sample_item(policy_id="care_supreme", name="Care Supreme", insurer="Care Health Insurance", fit=0.95, exp=0.16)
        display = build_policy_display(item, source_url="https://example.com")
        self.assertIn("Excellent", display.policy_fit_label)
        self.assertNotIn("ACTUALS", display.room_rent_label)
        self.assertIn("Positive", display.experience_summary)
        self.assertTrue(any("Meets your" in r for r in display.demo_reasons))
        self.assertTrue(any("Claims experience" in r for r in display.demo_reasons))

    def test_head_to_head_explains_winner(self):
        winner = _sample_item(policy_id="care_supreme", name="Care Supreme", insurer="Care Health Insurance", fit=0.95, exp=0.16)
        runner = _sample_item(policy_id="niva_reassure_2_platinum_plus", name="Niva Platinum+", insurer="Niva Bupa Health", fit=0.91, exp=0.13)
        h2h = build_head_to_head(winner, runner)
        self.assertIn("Care Supreme", h2h.summary)
        self.assertIn("Compared with", h2h.comparison_title)
        self.assertGreaterEqual(len(h2h.lines), 2)
        self.assertIsNotNone(h2h.overall_fit_delta)


if __name__ == "__main__":
    unittest.main()
