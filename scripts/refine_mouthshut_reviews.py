#!/usr/bin/env python3
"""
Enrich MouthShut reviews with per-review aspect scores and sentiment labels.

Visits each review detail page for structured aspect scores (Customer Service,
Claims Settlement, Premium, etc.).

Run:
    python scripts/refine_mouthshut_reviews.py
    python scripts/refine_mouthshut_reviews.py 20    # first 20 rows (smoke test)
"""

from __future__ import annotations

import csv
import json
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.services.mouthshut_parser import (
    ASPECT_LABELS,
    infer_sentiment,
    parse_reviewer_aspects,
    refined_overall_rating,
)
from app.services.review_refinement import refine_review

INPUT_CSV = ROOT / "data" / "raw" / "mouthshut_health_reviews.csv"
OUTPUT_CSV = ROOT / "data" / "processed" / "mouthshut_health_reviews_refined.csv"
SUMMARY_JSON = ROOT / "data" / "processed" / "mouthshut_aspect_summary.json"
ENRICH_RETRIES = 2


def build_driver():
    from selenium import webdriver
    from selenium.webdriver.chrome.options import Options
    from selenium.webdriver.chrome.service import Service
    from webdriver_manager.chrome import ChromeDriverManager

    options = Options()
    options.add_argument("--headless=new")
    options.add_argument("--disable-gpu")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--window-size=1920,1080")
    options.add_argument(
        "user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
    )
    return webdriver.Chrome(
        service=Service(ChromeDriverManager().install()),
        options=options,
    )


def safe_print(text: str) -> None:
    encoding = sys.stdout.encoding or "utf-8"
    print(text.encode(encoding, errors="replace").decode(encoding), flush=True)


def enrich_row(driver, row: dict) -> dict:
    from bs4 import BeautifulSoup

    url = row.get("review_url", "").strip()
    listing_rating = int(row.get("rating") or 3)
    aspects: dict[str, int] = {}

    if url:
        last_error: Exception | None = None
        for attempt in range(1, ENRICH_RETRIES + 1):
            try:
                driver.get(url)
                time.sleep(2.5)
                soup = BeautifulSoup(driver.page_source, "lxml")
                aspects = parse_reviewer_aspects(soup)
                last_error = None
                break
            except Exception as exc:
                last_error = exc
                safe_print(f"    enrich retry {attempt}/{ENRICH_RETRIES}: {exc}")
                time.sleep(3 * attempt)
        if last_error:
            safe_print(f"    warn: could not enrich {url[:60]}... ({last_error})")

    sentiment = infer_sentiment(row.get("content", ""), listing_rating, aspects)
    refined_rating = refined_overall_rating(aspects, listing_rating)

    enriched = dict(row)
    enriched["listing_rating"] = listing_rating
    enriched["refined_rating"] = refined_rating
    enriched["sentiment"] = sentiment
    for _label, key in ASPECT_LABELS.items():
        enriched[key] = aspects.get(key, "")
    return enriched


def nlp_ready_count(rows: list[dict]) -> tuple[int, int]:
    ready = 0
    for row in rows:
        result = refine_review(
            review_id="x",
            company_name=row["company_name"],
            rating=int(row["refined_rating"]),
            content=row.get("content", ""),
        )
        if result.nlp_ready:
            ready += 1
    return ready, len(rows)


def print_summary(rows: list[dict]) -> dict:
    safe_print("\n=== MOUTHSHUT REFINED SUMMARY ===\n")

    listing = Counter(int(r["listing_rating"]) for r in rows)
    refined = Counter(int(r["refined_rating"]) for r in rows)
    sentiment = Counter(r["sentiment"] for r in rows)
    ready, total = nlp_ready_count(rows)

    safe_print("Listing star (product page card):")
    for star in range(5, 0, -1):
        safe_print(f"  {star}*: {listing.get(star, 0)}")
    safe_print("")

    pos_listing = sum(listing[s] for s in (4, 5))
    neg_listing = sum(listing[s] for s in (1, 2))
    safe_print(
        f"Listing balance: {pos_listing} at 4-5* ({100*pos_listing/total:.0f}%), "
        f"{neg_listing} at 1-2* ({100*neg_listing/total:.0f}%)"
    )
    safe_print("")

    safe_print("Refined rating (reviewer aspect scores on detail page):")
    for star in range(5, 0, -1):
        safe_print(f"  {star}*: {refined.get(star, 0)}")
    safe_print("")

    safe_print("Inferred sentiment:")
    for label in ("positive", "neutral", "negative"):
        safe_print(f"  {label}: {sentiment.get(label, 0)}")
    safe_print("")

    safe_print(f"NLP-ready (refine_review rules): {ready}/{total}")
    safe_print("")

    aspect_keys = list(ASPECT_LABELS.values())
    by_company: dict[str, list[dict]] = defaultdict(list)
    for row in rows:
        by_company[row["company_name"]].append(row)

    safe_print("Per company (listing 4-5* / total):")
    for company in sorted(by_company):
        company_rows = by_company[company]
        pos = sum(1 for row in company_rows if int(row["listing_rating"]) >= 4)
        safe_print(f"  {company}: {pos}/{len(company_rows)} at 4-5*")

    return {
        "total": total,
        "listing_rating": {str(k): v for k, v in listing.items()},
        "refined_rating": {str(k): v for k, v in refined.items()},
        "sentiment": dict(sentiment),
        "nlp_ready": ready,
    }


def main() -> None:
    if not INPUT_CSV.exists():
        safe_print(f"Missing {INPUT_CSV}. Run collect_mouthshut_reviews.py first.")
        sys.exit(1)

    rows = list(csv.DictReader(INPUT_CSV.open(encoding="utf-8")))
    limit = int(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1].isdigit() else None
    if limit is not None:
        rows = rows[:limit]

    safe_print(f"Enriching {len(rows)} MouthShut reviews (visiting each review page)...")
    safe_print("Expect ~3-4 seconds per review.\n")

    fieldnames = [
        "company_name",
        "listing_rating",
        "refined_rating",
        "sentiment",
        "title",
        "content",
        "customer_service",
        "claims_settlement",
        "premium",
        "range_of_plans",
        "staff_attitude",
        "reviewed_at",
        "review_url",
        "source",
    ]

    OUTPUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    driver = build_driver()
    enriched_rows: list[dict] = []

    with OUTPUT_CSV.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        try:
            for index, row in enumerate(rows, 1):
                safe_print(
                    f"[{index}/{len(rows)}] {row['company_name']}: {row.get('title', '')[:50]}"
                )
                enriched = enrich_row(driver, row)
                enriched_rows.append(enriched)
                writer.writerow(enriched)
                handle.flush()
                if index % 10 == 0:
                    time.sleep(1)
        finally:
            driver.quit()

    summary = print_summary(enriched_rows)
    SUMMARY_JSON.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    safe_print(f"\nSaved: {OUTPUT_CSV}")
    safe_print(f"Saved: {SUMMARY_JSON}")


if __name__ == "__main__":
    main()
