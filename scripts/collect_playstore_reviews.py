"""
Collect REAL Play Store reviews for our 5 health insurance apps.

Uses google-play-scraper (not Selenium).

Modes:
    python scripts/collect_playstore_reviews.py
        All insurers, newest-only (legacy default).

    python scripts/collect_playstore_reviews.py --balanced
        Per app: 150 newest + 150 highest-rated (deduped), max 300.

    python scripts/collect_playstore_reviews.py --balanced --company "Star Health"
        Rebalance one insurer; keeps other rows in the CSV.

Output:
    data/raw/playstore_health_reviews.csv
"""

from __future__ import annotations

import argparse
import csv
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.constants.health_companies import HEALTH_INSURANCE_COMPANIES

OUTPUT_CSV = ROOT / "data" / "raw" / "playstore_health_reviews.csv"
REVIEWS_PER_APP = 300
BALANCED_NEWEST = 150
BALANCED_RATING = 150


def load_existing_rows() -> list[dict]:
    if not OUTPUT_CSV.exists():
        return []
    return list(csv.DictReader(OUTPUT_CSV.open(encoding="utf-8")))


def dedupe_key(row: dict) -> str:
    content = " ".join((row.get("content") or "").split()).lower()
    return f"{row.get('company_name')}|{content}"


def fetch_reviews(app_id: str, *, sort, count: int) -> list[dict]:
    from google_play_scraper import reviews

    batch, _ = reviews(app_id, lang="en", country="in", sort=sort, count=count)
    return batch


def collect_company(company, *, balanced: bool) -> list[dict]:
    from google_play_scraper import Sort

    rows: list[dict] = []
    seen: set[str] = set()

    def add_batch(batch: list[dict]) -> None:
        for review in batch:
            content = (review.get("content") or "").strip()
            if len(content) < 5:
                continue
            row = {
                "company_name": company.name,
                "app_id": company.play_store_app_id,
                "rating": review.get("score"),
                "content": content,
                "reviewed_at": review.get("at", ""),
                "source": "play_store",
            }
            key = dedupe_key(row)
            if key in seen:
                continue
            seen.add(key)
            rows.append(row)

    if balanced:
        print(f"  Phase 1: {BALANCED_NEWEST} newest")
        try:
            add_batch(fetch_reviews(company.play_store_app_id, sort=Sort.NEWEST, count=BALANCED_NEWEST))
        except Exception as exc:
            print(f"    newest FAILED: {exc}")
        time.sleep(2)
        print(f"  Phase 2: {BALANCED_RATING} highest-rated")
        try:
            add_batch(fetch_reviews(company.play_store_app_id, sort=Sort.RATING, count=BALANCED_RATING))
        except Exception as exc:
            print(f"    rating FAILED: {exc}")
        rows = rows[:REVIEWS_PER_APP]
    else:
        batch = fetch_reviews(company.play_store_app_id, sort=Sort.NEWEST, count=REVIEWS_PER_APP)
        add_batch(batch)

    pos = sum(1 for row in rows if int(row.get("rating") or 3) >= 4)
    neg = sum(1 for row in rows if int(row.get("rating") or 3) <= 2)
    print(f"  Got {len(rows)} reviews ({pos} at 4-5*, {neg} at 1-2*)")
    return rows


def save_csv(rows: list[dict]) -> None:
    OUTPUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = ["company_name", "app_id", "rating", "content", "reviewed_at", "source"]
    with OUTPUT_CSV.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Collect Play Store health insurance reviews.")
    parser.add_argument("--balanced", action="store_true", help="Mix newest + highest-rated reviews.")
    parser.add_argument("--company", help="Single insurer name (exact match).")
    return parser.parse_args()


def collect(*, balanced: bool = False, company_filter: str | None = None) -> None:
    try:
        from google_play_scraper import Sort  # noqa: F401
    except ImportError:
        print("Install: pip install google-play-scraper")
        sys.exit(1)

    companies = list(HEALTH_INSURANCE_COMPANIES)
    if company_filter:
        companies = [c for c in companies if c.name == company_filter]
        if not companies:
            print(f"No company matched: {company_filter}")
            sys.exit(1)

    all_rows: list[dict] = []
    if company_filter:
        all_rows = [row for row in load_existing_rows() if row["company_name"] != company_filter]
    elif not balanced:
        all_rows = []

    for company in companies:
        print(f"\nCollecting: {company.name} ({company.play_store_app_id})")
        try:
            all_rows.extend(collect_company(company, balanced=balanced))
        except Exception as exc:
            print(f"  FAILED: {exc}")
        time.sleep(2)

    if not all_rows:
        print("\nNo reviews collected.")
        sys.exit(1)

    save_csv(all_rows)
    print(f"\nSUCCESS: saved {len(all_rows)} reviews to {OUTPUT_CSV}")
    for company in HEALTH_INSURANCE_COMPANIES:
        count = sum(1 for row in all_rows if row["company_name"] == company.name)
        if count:
            stars = [int(row["rating"]) for row in all_rows if row["company_name"] == company.name]
            pos = sum(1 for s in stars if s >= 4)
            print(f"  - {company.name}: {count} ({pos} at 4-5*)")


if __name__ == "__main__":
    args = parse_args()
    collect(balanced=args.balanced, company_filter=args.company)
