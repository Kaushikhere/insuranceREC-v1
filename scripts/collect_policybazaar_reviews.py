"""
Collect health insurance reviews from PolicyBazaar using requests + BeautifulSoup.

PolicyBazaar embeds full review text in the page HTML (no Selenium needed).

Run:
    python scripts/collect_policybazaar_reviews.py

Output:
    data/raw/policybazaar_health_reviews.csv
"""

from __future__ import annotations

import csv
import re
import sys
import time
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.constants.policybazaar_companies import POLICYBAZAAR_HEALTH_COMPANIES

OUTPUT_CSV = ROOT / "data" / "raw" / "policybazaar_health_reviews.csv"
REVIEWS_PER_COMPANY = 20
TARGET_POSITIVE = 10  # 4-5 star
TARGET_NEGATIVE = 10  # 1-3 star
REQUEST_DELAY_SEC = 2
USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
)


@dataclass
class ScrapedReview:
    company_name: str
    rating: int
    title: str
    content: str
    reviewer_name: str
    reviewed_at: str
    review_url: str


def safe_print(text: str) -> None:
    encoding = sys.stdout.encoding or "utf-8"
    print(text.encode(encoding, errors="replace").decode(encoding), flush=True)


def fetch_html(url: str) -> str:
    import requests

    response = requests.get(
        url,
        headers={"User-Agent": USER_AGENT},
        timeout=30,
    )
    response.raise_for_status()
    return response.text


def extract_review_text(description) -> str:
    if not description:
        return ""

    parts: list[str] = []
    for paragraph in description.select("p"):
        text = paragraph.get_text(" ", strip=True)
        text = re.sub(r"\s+", " ", text)
        text = text.replace(" ... ", " ").replace("...", " ").strip()
        if text:
            parts.append(text)
    return " ".join(parts).strip()


def parse_reviews_from_html(
    html: str,
    company_name: str,
    page_url: str,
) -> list[ScrapedReview]:
    from bs4 import BeautifulSoup

    soup = BeautifulSoup(html, "lxml")
    results: list[ScrapedReview] = []

    for index, card in enumerate(soup.select(".review.hideshow"), 1):
        title_el = card.select_one(".heading")
        title = title_el.get_text(strip=True) if title_el else ""

        rating = len(card.select(".star_rig.on"))
        if rating == 0:
            rating = 3

        content = extract_review_text(card.select_one(".description"))
        if len(content) < 20:
            continue

        reviewer_name = ""
        name_el = card.select_one(".name")
        if name_el:
            reviewer_name = name_el.get_text(strip=True)

        reviewed_at = ""
        date_el = card.select_one(".date")
        if date_el:
            reviewed_at = date_el.get_text(strip=True)

        review_url = f"{page_url}#review-{index}"

        results.append(
            ScrapedReview(
                company_name=company_name,
                rating=rating,
                title=title,
                content=content,
                reviewer_name=reviewer_name,
                reviewed_at=reviewed_at,
                review_url=review_url,
            )
        )

    return results


def pick_balanced_reviews(
    reviews: list[ScrapedReview],
    limit: int,
) -> list[ScrapedReview]:
    positive = [review for review in reviews if review.rating >= 4]
    negative = [review for review in reviews if review.rating <= 3]

    selected: list[ScrapedReview] = []
    selected.extend(negative[:TARGET_NEGATIVE])
    selected.extend(positive[:TARGET_POSITIVE])

    if len(selected) < limit:
        seen = {review.content for review in selected}
        for review in reviews:
            if review.content in seen:
                continue
            selected.append(review)
            seen.add(review.content)
            if len(selected) >= limit:
                break

    return selected[:limit]


def save_csv(rows: list[ScrapedReview]) -> None:
    OUTPUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = [
        "company_name",
        "rating",
        "title",
        "content",
        "reviewer_name",
        "reviewed_at",
        "review_url",
        "source",
    ]

    with OUTPUT_CSV.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            writer.writerow(
                {
                    "company_name": row.company_name,
                    "rating": row.rating,
                    "title": row.title,
                    "content": row.content,
                    "reviewer_name": row.reviewer_name,
                    "reviewed_at": row.reviewed_at,
                    "review_url": row.review_url,
                    "source": "policybazaar",
                }
            )


def collect() -> None:
    all_rows: list[ScrapedReview] = []

    for company in POLICYBAZAAR_HEALTH_COMPANIES:
        safe_print(f"\nCollecting: {company.name}")
        safe_print(f"  URL: {company.reviews_url}")

        try:
            html = fetch_html(company.reviews_url)
            reviews = parse_reviews_from_html(html, company.name, company.reviews_url)
            picked = pick_balanced_reviews(reviews, REVIEWS_PER_COMPANY)
            safe_print(
                f"  Found {len(reviews)} on page, selected {len(picked)} "
                f"({sum(1 for r in picked if r.rating >= 4)} positive, "
                f"{sum(1 for r in picked if r.rating <= 3)} negative/neutral)"
            )
            all_rows.extend(picked)
        except Exception as exc:
            safe_print(f"  FAILED: {exc}")

        time.sleep(REQUEST_DELAY_SEC)

    if not all_rows:
        safe_print("\nNo reviews collected.")
        sys.exit(1)

    save_csv(all_rows)
    safe_print(f"\nSUCCESS: saved {len(all_rows)} reviews to {OUTPUT_CSV}")

    for company in POLICYBAZAAR_HEALTH_COMPANIES:
        count = sum(1 for row in all_rows if row.company_name == company.name)
        stars = sorted(row.rating for row in all_rows if row.company_name == company.name)
        safe_print(f"  - {company.name}: {count} reviews {stars}")


if __name__ == "__main__":
    collect()
