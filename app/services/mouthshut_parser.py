"""
Parse MouthShut per-review aspect ratings from review detail pages.
"""

from __future__ import annotations

import re
from typing import Any

from bs4 import BeautifulSoup

ASPECT_LABELS = {
    "Customer Service": "customer_service",
    "Claims Settlement": "claims_settlement",
    "Premium": "premium",
    "Range of Plans": "range_of_plans",
    "Staff Attitude": "staff_attitude",
}

POSITIVE_HINTS = (
    "excellent",
    "great",
    "good",
    "satisfied",
    "recommend",
    "smooth",
    "quick settlement",
    "timely",
    "happy",
    "best",
    "fabulous",
    "brilliant",
    "positive",
    "helpful",
    "worth",
)

NEGATIVE_HINTS = (
    "fraud",
    "reject",
    "worst",
    "pathetic",
    "scam",
    "terrible",
    "disappoint",
    "poor",
    "bad",
    "useless",
    "denied",
    "horrible",
    "never buy",
    "cheat",
    "loot",
)


def express_score(express_div) -> int:
    score = 0
    for div in express_div.find_all("div", recursive=False):
        classes = " ".join(div.get("class", []))
        if "unrated" in classes:
            continue
        if "bgcolor" in classes:
            score += 1
    return score


def parse_reviewer_aspects(soup: BeautifulSoup) -> dict[str, int]:
    """Aspect scores inside .user-review = this reviewer's ratings."""
    root = soup.select_one(".user-review")
    if not root:
        return {}

    results: dict[str, int] = {}
    for row in root.select(".row"):
        label_p = row.select_one("p")
        express = row.select_one(".express-ratings")
        if not label_p or not express:
            continue
        label = label_p.get_text(strip=True).replace(":", "").strip()
        key = ASPECT_LABELS.get(label)
        if not key or key in results:
            continue
        results[key] = express_score(express)
    return results


def infer_sentiment(
    content: str,
    listing_rating: int,
    aspect_scores: dict[str, int],
) -> str:
    text = content.lower()
    positive_hits = sum(1 for word in POSITIVE_HINTS if word in text)
    negative_hits = sum(1 for word in NEGATIVE_HINTS if word in text)

    if aspect_scores:
        aspect_avg = sum(aspect_scores.values()) / len(aspect_scores)
    else:
        aspect_avg = listing_rating

    if aspect_avg >= 4 or (positive_hits > negative_hits and positive_hits >= 2):
        return "positive"
    if aspect_avg <= 2 or listing_rating <= 2 or negative_hits > positive_hits:
        return "negative"
    if positive_hits == negative_hits == 0 and listing_rating >= 4:
        return "positive"
    return "neutral"


def refined_overall_rating(aspect_scores: dict[str, int], listing_rating: int) -> int:
    if aspect_scores:
        return max(1, min(5, round(sum(aspect_scores.values()) / len(aspect_scores))))
    return listing_rating
