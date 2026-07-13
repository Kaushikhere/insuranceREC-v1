"""
Collect health insurance reviews from InsuranceDekho user-review pages.

Uses requests + BeautifulSoup (no Selenium). Skips broker-only praise where possible.

Run:
    python scripts/collect_insurancedekho_reviews.py
    python scripts/collect_insurancedekho_reviews.py --company "HDFC ERGO Health"

Output:
    data/raw/insurancedekho_health_reviews.csv
"""

from __future__ import annotations

import csv
import hashlib
import re
import sys
import time
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.constants.insurancedekho_companies import INSURANCEDEKHO_HEALTH_COMPANIES
from app.services.aspect_tagging_guards import _sentence_targets_third_party

OUTPUT_CSV = ROOT / "data" / "raw" / "insurancedekho_health_reviews.csv"
REVIEWS_PER_COMPANY = 35
REQUEST_DELAY_SEC = 2
USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
)

SKIP_TITLES = {
    "Whom do you want the insurance for ?",
    "Choose required Coverage for yourself?",
    "Where do you live ?",
    "Check Premium",
    "Select your city",
    "Enter your age",
}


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

    response = requests.get(url, headers={"User-Agent": USER_AGENT}, timeout=30)
    response.raise_for_status()
    return response.text


def broker_only_review(content: str) -> bool:
    sentences = [part.strip() for part in re.split(r"(?<=[.!?\n])\s+", content) if part.strip()]
    if not sentences:
        return True
    insurer_markers = ("hdfc", "ergo", "care", "star", "icici", "lombard", "niva", "bupa", "claim", "cashless", "hospital")
    for sentence in sentences:
        lowered = sentence.lower()
        if any(marker in lowered for marker in insurer_markers):
            return False
    return all(_sentence_targets_third_party(sentence) for sentence in sentences)


def parse_reviews_from_html(html: str, company_name: str, page_url: str) -> list[ScrapedReview]:
    from bs4 import BeautifulSoup

    soup = BeautifulSoup(html, "lxml")
    results: list[ScrapedReview] = []
    seen_content: set[str] = set()

    for h3 in soup.find_all("h3"):
        title = h3.get_text(strip=True)
        if title in SKIP_TITLES or len(title) < 5:
            continue

        paragraph = h3.find_next("p")
        content = paragraph.get_text(" ", strip=True) if paragraph else ""
        if len(content) < 40:
            continue

        content_key = re.sub(r"\s+", " ", content.lower())
        if content_key in seen_content:
            continue
        seen_content.add(content_key)

        parent = h3.find_parent("div", class_=re.compile("review|rating|card|box", re.I)) or h3.parent
        rating = 4
        if parent:
            stars = parent.select(".on, .active, .filled, i.rated, .star-fill")
            if stars:
                rating = min(5, max(1, len(stars)))

        reviewer_name = ""
        if parent:
            author_el = parent.select_one(".author, .userName, .name, .reviewer")
            if author_el:
                reviewer_name = author_el.get_text(strip=True)

        link = h3.find_parent("a") or (paragraph.find_parent("a") if paragraph else None)
        review_url = ""
        if link and link.get("href"):
            review_url = link["href"]
            if review_url and not review_url.startswith("http"):
                review_url = "https://www.insurancedekho.com" + review_url
        if not review_url:
            digest = hashlib.sha256(f"{company_name}|{title}|{content_key}".encode()).hexdigest()[:12]
            review_url = f"{page_url}#review-{digest}"

        results.append(
            ScrapedReview(
                company_name=company_name,
                rating=rating,
                title=title,
                content=content,
                reviewer_name=reviewer_name,
                reviewed_at="",
                review_url=review_url,
            )
        )

    return results


def pick_reviews(reviews: list[ScrapedReview], limit: int) -> list[ScrapedReview]:
    insurer_specific = [review for review in reviews if not broker_only_review(review.content)]
    broker_praise = [review for review in reviews if broker_only_review(review.content)]

    selected: list[ScrapedReview] = []
    selected.extend(insurer_specific[: max(1, limit - 5)])
    if len(selected) < limit:
        selected.extend(broker_praise[: limit - len(selected)])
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
                    "source": "insurancedekho",
                }
            )


def parse_company_filter(argv: list[str]) -> str | None:
    for index, arg in enumerate(argv):
        if arg == "--company" and index + 1 < len(argv):
            return argv[index + 1]
    return None


def collect(company_filter: str | None = None) -> None:
    companies = list(INSURANCEDEKHO_HEALTH_COMPANIES)
    if company_filter:
        companies = [company for company in companies if company.name == company_filter]
        if not companies:
            safe_print(f"No company matched: {company_filter}")
            sys.exit(1)

    all_rows: list[ScrapedReview] = []
    for company in companies:
        safe_print(f"\nCollecting: {company.name}")
        safe_print(f"  URL: {company.reviews_url}")
        try:
            html = fetch_html(company.reviews_url)
            reviews = parse_reviews_from_html(html, company.name, company.reviews_url)
            picked = pick_reviews(reviews, REVIEWS_PER_COMPANY)
            insurer_specific = sum(1 for review in picked if not broker_only_review(review.content))
            safe_print(
                f"  Found {len(reviews)} on page, selected {len(picked)} "
                f"({insurer_specific} insurer-specific, {len(picked) - insurer_specific} broker-heavy)"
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
    for company in INSURANCEDEKHO_HEALTH_COMPANIES:
        count = sum(1 for row in all_rows if row.company_name == company.name)
        if count:
            safe_print(f"  - {company.name}: {count}")


if __name__ == "__main__":
    collect(company_filter=parse_company_filter(sys.argv))
