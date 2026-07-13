"""
Collect health insurance reviews from MouthShut using Selenium + BeautifulSoup.

Modes:
    python scripts/collect_mouthshut_reviews.py
        Positive-heavy rebalance (default): 35x 4-5* + 15x 1-2* per insurer.
        Replaces the raw CSV and saves after each company.

    python scripts/collect_mouthshut_reviews.py --company "Star Health"
        Rebalance one insurer only (useful for testing).

    python scripts/collect_mouthshut_reviews.py --restore
        Rebuild raw CSV from the last refined backup.
"""

from __future__ import annotations

import csv
import re
import sys
import time
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.constants.mouthshut_companies import MOUTHSHUT_HEALTH_COMPANIES

OUTPUT_CSV = ROOT / "data" / "raw" / "mouthshut_health_reviews.csv"
REFINED_CSV = ROOT / "data" / "processed" / "mouthshut_health_reviews_refined.csv"

TARGET_POSITIVE = 40  # listing card 4-5* per insurer
TARGET_NEGATIVE = 10  # listing card 1-2* per insurer
MAX_POSITIVE_PAGES = 35  # rating-sorted + default scan for positives
MAX_NEGATIVE_PAGES = 12  # negatives appear early on default listing
DELAY_BETWEEN_PAGES_SEC = 3
PAGE_LOAD_RETRIES = 3


@dataclass
class ScrapedReview:
    company_name: str
    rating: int
    title: str
    content: str
    reviewed_at: str
    review_url: str


def safe_print(text: str) -> None:
    encoding = sys.stdout.encoding or "utf-8"
    print(text.encode(encoding, errors="replace").decode(encoding), flush=True)


def dedupe_key(review: ScrapedReview | dict) -> str:
    url = (review.review_url if isinstance(review, ScrapedReview) else review.get("review_url") or "").strip()
    if url:
        return url.lower()
    content = review.content if isinstance(review, ScrapedReview) else review.get("content", "")
    return re.sub(r"\s+", " ", (content or "").lower().strip())


def load_csv_rows(path: Path) -> list[dict]:
    if not path.exists():
        return []
    return list(csv.DictReader(path.open(encoding="utf-8")))


def rows_to_reviews(rows: list[dict]) -> list[ScrapedReview]:
    return [
        ScrapedReview(
            company_name=row["company_name"],
            rating=int(row.get("rating") or row.get("listing_rating") or 3),
            title=row.get("title", ""),
            content=row.get("content", ""),
            reviewed_at=row.get("reviewed_at", ""),
            review_url=row.get("review_url", ""),
        )
        for row in rows
    ]


def write_csv(rows: list[ScrapedReview]) -> None:
    OUTPUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = ["company_name", "rating", "title", "content", "reviewed_at", "review_url", "source"]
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
                    "reviewed_at": row.reviewed_at,
                    "review_url": row.review_url,
                    "source": "mouthshut",
                }
            )


def restore_raw_from_refined() -> int:
    if not REFINED_CSV.exists():
        safe_print(f"Missing {REFINED_CSV}")
        return 0
    reviews = rows_to_reviews(load_csv_rows(REFINED_CSV))
    write_csv(reviews)
    safe_print(f"Restored {len(reviews)} reviews from refined backup -> {OUTPUT_CSV}")
    print_rating_summary(reviews)
    return len(reviews)


def build_driver(headless: bool = True):
    from selenium import webdriver
    from selenium.webdriver.chrome.options import Options
    from selenium.webdriver.chrome.service import Service
    from webdriver_manager.chrome import ChromeDriverManager

    options = Options()
    if headless:
        options.add_argument("--headless=new")
    options.add_argument("--disable-gpu")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--window-size=1920,1080")
    options.add_argument("--log-level=3")
    options.add_argument(
        "user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
    )
    return webdriver.Chrome(
        service=Service(ChromeDriverManager().install()),
        options=options,
    )


def page_url(base_url: str, page_number: int) -> str:
    if page_number <= 1:
        return base_url
    return f"{base_url}-page-{page_number}"


def sorted_rating_page_url(base_url: str, page_number: int) -> str:
    """MouthShut highest-rated listing (positives appear on early pages)."""
    stem = f"{base_url}-sort-rating-order-d"
    return page_url(stem, page_number)


def fetch_rendered_html(driver, url: str) -> str:
    from selenium.webdriver.common.by import By
    from selenium.webdriver.support import expected_conditions as EC
    from selenium.webdriver.support.ui import WebDriverWait

    last_error: Exception | None = None
    for attempt in range(1, PAGE_LOAD_RETRIES + 1):
        try:
            driver.get(url)
            WebDriverWait(driver, 25).until(
                EC.presence_of_element_located((By.CSS_SELECTOR, ".review"))
            )
            time.sleep(2)
            return driver.page_source
        except Exception as exc:
            last_error = exc
            safe_print(f"    Attempt {attempt}/{PAGE_LOAD_RETRIES} failed: {exc}")
            time.sleep(5 * attempt)
    raise last_error or RuntimeError(f"Failed to load {url}")


def parse_reviews_from_html(html: str, company_name: str, review_slug: str) -> list[ScrapedReview]:
    from bs4 import BeautifulSoup

    soup = BeautifulSoup(html, "lxml")
    results: list[ScrapedReview] = []

    for card in soup.select(".review"):
        title_el = card.select_one("strong") or card.select_one(f"a[href*='{review_slug}']")
        title = title_el.get_text(strip=True) if title_el else ""

        review_url = ""
        link = card.select_one(f"a[href*='{review_slug}']")
        if link and link.get("href"):
            review_url = link["href"]

        rating = len(card.select("i.rated-star"))
        if rating == 0:
            rating = 3

        reviewed_at = ""
        for span in card.select(".rating span"):
            text = span.get_text(strip=True)
            if text and not text.isdigit():
                reviewed_at = text
                break

        paragraphs = [p.get_text(strip=True) for p in card.select(".reviewdata p")]
        paragraphs = [p for p in paragraphs if p]
        content = "\n".join(paragraphs).strip() or title

        if len(content) < 15:
            continue

        results.append(
            ScrapedReview(
                company_name=company_name,
                rating=rating,
                title=title,
                content=content,
                reviewed_at=reviewed_at,
                review_url=review_url,
            )
        )

    return results


def scrape_pages(
    driver,
    company,
    *,
    url_builder,
    label: str,
    max_pages: int,
    positive: list[ScrapedReview],
    negative: list[ScrapedReview],
    seen: set[str],
    positives_only: bool = False,
    negatives_only: bool = False,
) -> bool:
    """Return False if the first page fails (caller may try a fallback URL)."""
    stale_pages = 0
    prev_positive = len(positive)

    for page_number in range(1, max_pages + 1):
        need_positive = len(positive) < TARGET_POSITIVE
        need_negative = len(negative) < TARGET_NEGATIVE
        if positives_only and not need_positive:
            break
        if negatives_only and not need_negative:
            break
        if not positives_only and not negatives_only and not need_positive and not need_negative:
            break

        url = url_builder(company.product_url, page_number)
        safe_print(f"  [{label}] page {page_number}")

        try:
            html = fetch_rendered_html(driver, url)
        except Exception as exc:
            safe_print(f"    Page load failed: {exc}")
            return page_number > 1

        page_reviews = parse_reviews_from_html(html, company.name, company.review_slug)
        safe_print(
            f"    {len(page_reviews)} cards | pos {len(positive)}/{TARGET_POSITIVE}, "
            f"neg {len(negative)}/{TARGET_NEGATIVE}"
        )

        if not page_reviews:
            break

        for review in page_reviews:
            key = dedupe_key(review)
            if key in seen:
                continue
            seen.add(key)

            if positives_only:
                if review.rating >= 4 and len(positive) < TARGET_POSITIVE:
                    positive.append(review)
            elif negatives_only:
                if review.rating <= 2 and len(negative) < TARGET_NEGATIVE:
                    negative.append(review)

        if positives_only:
            if len(positive) == prev_positive:
                stale_pages += 1
                if stale_pages >= 5:
                    safe_print("    No new positives in 5 pages — stopping positive scan")
                    break
            else:
                stale_pages = 0
                prev_positive = len(positive)

        time.sleep(DELAY_BETWEEN_PAGES_SEC)

    return True


def scrape_company_positive_heavy(driver, company) -> list[ScrapedReview]:
    """
    Three-step collection per insurer:
    1. Rating-sorted listing pages (4-5* appear first)
    2. Default listing scan for any remaining positives
    3. Default listing early pages for negatives
    """
    positive: list[ScrapedReview] = []
    negative: list[ScrapedReview] = []
    seen: set[str] = set()

    safe_print("  Phase 1: rating-sorted pages (positives first)")
    sorted_ok = scrape_pages(
        driver,
        company,
        url_builder=sorted_rating_page_url,
        label="sorted",
        max_pages=MAX_POSITIVE_PAGES,
        positive=positive,
        negative=negative,
        seen=seen,
        positives_only=True,
    )

    if len(positive) < TARGET_POSITIVE:
        safe_print("  Phase 2: default listing scan for more positives")
        scrape_pages(
            driver,
            company,
            url_builder=page_url,
            label="default+",
            max_pages=MAX_POSITIVE_PAGES,
            positive=positive,
            negative=negative,
            seen=seen,
            positives_only=True,
        )

    safe_print("  Phase 3: default listing for negatives")
    scrape_pages(
        driver,
        company,
        url_builder=page_url,
        label="default-",
        max_pages=MAX_NEGATIVE_PAGES,
        positive=positive,
        negative=negative,
        seen=seen,
        negatives_only=True,
    )

    if not sorted_ok and len(positive) == 0:
        safe_print("  Warning: rating-sorted URL may not have worked for this insurer")

    collected = negative[:TARGET_NEGATIVE] + positive[:TARGET_POSITIVE]
    if len(positive) < TARGET_POSITIVE:
        safe_print(f"  Warning: only {len(positive)}/{TARGET_POSITIVE} positive listing cards")
    if len(negative) < TARGET_NEGATIVE:
        safe_print(f"  Warning: only {len(negative)}/{TARGET_NEGATIVE} negative listing cards")
    return collected


def print_rating_summary(rows: list[ScrapedReview]) -> None:
    stars = Counter(review.rating for review in rows)
    pos = sum(stars[r] for r in (4, 5) if r in stars)
    neg = sum(stars[r] for r in (1, 2) if r in stars)
    safe_print(f"\nStar distribution: {dict(sorted(stars.items()))}")
    safe_print(f"  4-5* (positive): {pos} ({100 * pos / max(1, len(rows)):.0f}%)")
    safe_print(f"  1-2* (negative): {neg} ({100 * neg / max(1, len(rows)):.0f}%)")


def parse_company_filter(argv: list[str]) -> str | None:
    for index, arg in enumerate(argv):
        if arg == "--company" and index + 1 < len(argv):
            return argv[index + 1]
    return None


def rebalance(headless: bool = True, *, company_filter: str | None = None) -> None:
    companies = list(MOUTHSHUT_HEALTH_COMPANIES)
    if company_filter:
        companies = [c for c in companies if c.name == company_filter]
        if not companies:
            safe_print(f"No company matched: {company_filter}")
            sys.exit(1)

    all_rows: list[ScrapedReview] = []
    if company_filter is None:
        write_csv([])
    elif OUTPUT_CSV.exists():
        all_rows = [
            row
            for row in rows_to_reviews(load_csv_rows(OUTPUT_CSV))
            if row.company_name != company_filter
        ]
        write_csv(all_rows)

    safe_print(
        f"=== MOUTHSHUT REBALANCE ({TARGET_POSITIVE} pos + {TARGET_NEGATIVE} neg per insurer) ===\n"
    )

    for company in companies:
        safe_print(f"\nCollecting: {company.name}")
        driver = None
        try:
            driver = build_driver(headless=headless)
            rows = scrape_company_positive_heavy(driver, company)
            pos = sum(1 for row in rows if row.rating >= 4)
            neg = sum(1 for row in rows if row.rating <= 2)
            safe_print(f"  Done: {len(rows)} reviews ({pos} at 4-5*, {neg} at 1-2*)")
            all_rows.extend(rows)
            write_csv(all_rows)
            safe_print(f"  Saved running total: {len(all_rows)} reviews")
        except Exception as exc:
            safe_print(f"  FAILED: {exc}")
        finally:
            if driver:
                driver.quit()
        time.sleep(2)

    if not all_rows:
        safe_print("\nNo reviews collected.")
        sys.exit(1)

    safe_print(f"\nSUCCESS: {len(all_rows)} reviews -> {OUTPUT_CSV}")
    for company in MOUTHSHUT_HEALTH_COMPANIES:
        company_rows = [row for row in all_rows if row.company_name == company.name]
        if not company_rows:
            continue
        pos = sum(1 for row in company_rows if row.rating >= 4)
        safe_print(f"  - {company.name}: {len(company_rows)} ({pos} at 4-5*)")
    print_rating_summary(all_rows)


if __name__ == "__main__":
    if "--restore" in sys.argv:
        restore_raw_from_refined()
    else:
        rebalance(company_filter=parse_company_filter(sys.argv))
