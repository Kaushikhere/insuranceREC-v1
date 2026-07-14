"""Unit tests for why-not / lost-because diagnosis."""

from __future__ import annotations

import unittest
from types import SimpleNamespace

from app.services.why_not import WhyNotResult, diagnose_lost_because, explain_rankings


def _item(
    *,
    name: str,
    insurer: str,
    fit: float,
    premium: int | None,
    features: dict[str, float],
) -> SimpleNamespace:
    breakdown = [
        SimpleNamespace(
            feature=SimpleNamespace(value=key),
            feature_label=key,
            score=score,
        )
        for key, score in features.items()
    ]
    return SimpleNamespace(
        policy_fit=fit,
        policy=SimpleNamespace(
            policy_name=name,
            insurer=insurer,
            premium_indicative_annual=premium,
        ),
        feature_breakdown=breakdown,
    )


class WhyNotTests(unittest.TestCase):
    def test_winner_is_top_match(self):
        ordered = [
            _item(
                name="A",
                insurer="Care",
                fit=0.9,
                premium=15000,
                features={"room_rent": 1.0},
            ),
            _item(
                name="B",
                insurer="HDFC",
                fit=0.88,
                premium=19000,
                features={"room_rent": 0.96},
            ),
        ]
        why = diagnose_lost_because(ordered, 0)
        self.assertEqual(why.lost_because, "Winner")
        self.assertIn("Top match", why.lost_because_label)

    def test_lower_fit_lists_feature_gaps(self):
        ordered = [
            _item(
                name="Care Supreme",
                insurer="Care",
                fit=0.9,
                premium=15800,
                features={"room_rent": 1.0, "restoration": 1.0},
            ),
            _item(
                name="Secure+",
                insurer="HDFC",
                fit=0.887,
                premium=19200,
                features={"room_rent": 0.96, "restoration": 0.95},
            ),
        ]
        why = diagnose_lost_because(ordered, 1)
        self.assertIn("Lower fit", why.lost_because)
        self.assertIn("Room", why.lost_because_label)
        self.assertFalse(why.is_duplicate_profile)

    def test_same_fit_higher_premium(self):
        ordered = [
            _item(
                name="Supreme",
                insurer="Care",
                fit=0.9,
                premium=15800,
                features={"room_rent": 1.0},
            ),
            _item(
                name="Ultimate",
                insurer="Care",
                fit=0.9,
                premium=17200,
                features={"room_rent": 1.0},
            ),
        ]
        why = diagnose_lost_because(ordered, 1)
        self.assertIn("higher premium", why.lost_because)
        self.assertIn("estimated premium", why.lost_because_label)

    def test_duplicate_brochure_annotation(self):
        ordered = [
            _item(
                name="Elevate",
                insurer="ICICI Lombard Health",
                fit=0.884,
                premium=17200,
                features={"room_rent": 0.96},
            ),
            _item(
                name="AdvantEdge",
                insurer="ICICI Lombard Health",
                fit=0.884,
                premium=16800,
                features={"room_rent": 0.96},
            ),
        ]
        # Same fit, AdvantEdge cheaper — not premium gap upward.
        # Force equal premium so duplicate branch triggers.
        ordered[1].policy.premium_indicative_annual = 17200
        why = diagnose_lost_because(ordered, 1)
        self.assertTrue(why.is_duplicate_profile)
        self.assertEqual(why.similar_brochure_to, "Elevate")
        self.assertIn("duplicate brochure", why.lost_because)

    def test_explain_rankings_length(self):
        ordered = [
            _item(name="A", insurer="Care", fit=0.9, premium=1, features={"a": 1.0}),
            _item(name="B", insurer="HDFC", fit=0.8, premium=2, features={"a": 0.9}),
        ]
        results = explain_rankings(ordered)
        self.assertEqual(len(results), 2)
        self.assertIsInstance(results[0], WhyNotResult)


if __name__ == "__main__":
    unittest.main()
