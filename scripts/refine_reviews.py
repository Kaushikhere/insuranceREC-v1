#!/usr/bin/env python3
"""
Refine collected Play Store reviews before NLP.

Steps:
  1. Load reviews from PostgreSQL
  2. Clean text and remove exact duplicates
  3. Classify aspect (claims, hospital network, app, etc.)
  4. Assign quality tier (high / medium / low)
  5. Export refined CSV files for the next pipeline stage

Run:
    python scripts/refine_reviews.py
"""

from __future__ import annotations

import csv
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from sqlalchemy.orm import joinedload

from app.core.database import SessionLocal
from app.models.review import Review
from app.services.review_refinement import QualityTier, RefinedReview, ReviewAspect, refine_review

OUTPUT_DIR = ROOT / "data" / "processed"
ALL_REFINED_CSV = OUTPUT_DIR / "refined_reviews_all.csv"
NLP_READY_CSV = OUTPUT_DIR / "refined_reviews_nlp_ready.csv"
EXCLUDED_CSV = OUTPUT_DIR / "refined_reviews_excluded.csv"
SUMMARY_JSON = OUTPUT_DIR / "refinement_summary.json"


def load_and_deduplicate_reviews(db) -> list[tuple[Review, str]]:
    """Load Play Store reviews; drop exact duplicate content per company."""
    from app.services.review_dedupe import content_dedupe_key

    rows = (
        db.query(Review)
        .filter(Review.source == "play_store")
        .options(joinedload(Review.company))
        .order_by(Review.created_at)
        .all()
    )

    seen: set[tuple[str, str, str]] = set()
    unique_rows: list[tuple[Review, str]] = []

    for review in rows:
        company_name = review.company.name
        key = content_dedupe_key(
            source=review.source,
            company_name=company_name,
            content=review.content,
        )
        if key in seen:
            continue
        seen.add(key)
        unique_rows.append((review, company_name))

    return unique_rows


def write_csv(path: Path, rows: list[RefinedReview]) -> None:
    fieldnames = [
        "review_id",
        "company_name",
        "rating",
        "cleaned_content",
        "word_count",
        "primary_aspect",
        "quality_tier",
        "nlp_ready",
        "exclude_reason",
        "aspect_scores",
        "original_content",
    ]
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            writer.writerow(
                {
                    "review_id": row.review_id,
                    "company_name": row.company_name,
                    "rating": row.rating,
                    "cleaned_content": row.cleaned_content,
                    "word_count": row.word_count,
                    "primary_aspect": row.primary_aspect.value,
                    "quality_tier": row.quality_tier.value,
                    "nlp_ready": row.nlp_ready,
                    "exclude_reason": row.exclude_reason or "",
                    "aspect_scores": json.dumps(row.aspect_scores),
                    "original_content": row.original_content,
                }
            )


def print_summary(
    raw_count: int,
    unique_count: int,
    refined_rows: list[RefinedReview],
) -> dict:
    duplicates_removed = raw_count - unique_count
    nlp_ready = [row for row in refined_rows if row.nlp_ready]
    excluded = [row for row in refined_rows if not row.nlp_ready]

    aspect_counts = Counter(row.primary_aspect.value for row in refined_rows)
    quality_counts = Counter(row.quality_tier.value for row in refined_rows)
    company_nlp_counts = Counter(row.company_name for row in nlp_ready)

    print("=== REVIEW REFINEMENT SUMMARY ===\n")
    print(f"Raw reviews in DB:        {raw_count}")
    print(f"Duplicates removed:       {duplicates_removed}")
    print(f"Unique reviews kept:      {unique_count}")
    print(f"NLP-ready reviews:        {len(nlp_ready)}")
    print(f"Excluded from core NLP:   {len(excluded)}")
    print()

    print("Quality tiers:")
    for tier in (QualityTier.HIGH.value, QualityTier.MEDIUM.value, QualityTier.LOW.value):
        print(f"  {tier}: {quality_counts.get(tier, 0)}")
    print()

    print("Primary aspects:")
    for aspect, count in aspect_counts.most_common():
        print(f"  {aspect}: {count}")
    print()

    print("NLP-ready by company:")
    for company, count in company_nlp_counts.most_common():
        print(f"  {company}: {count}")
    print()

    print("Output files:")
    print(f"  {ALL_REFINED_CSV}")
    print(f"  {NLP_READY_CSV}")
    print(f"  {EXCLUDED_CSV}")
    print(f"  {SUMMARY_JSON}")

    return {
        "raw_count": raw_count,
        "duplicates_removed": duplicates_removed,
        "unique_count": unique_count,
        "nlp_ready_count": len(nlp_ready),
        "excluded_count": len(excluded),
        "quality_tiers": dict(quality_counts),
        "aspects": dict(aspect_counts),
        "nlp_ready_by_company": dict(company_nlp_counts),
    }


def main() -> None:
    db = SessionLocal()
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    raw_count = db.query(Review).filter(Review.source == "play_store").count()
    unique_rows = load_and_deduplicate_reviews(db)

    refined_rows: list[RefinedReview] = []
    for review, company_name in unique_rows:
        refined_rows.append(
            refine_review(
                review_id=str(review.id),
                company_name=company_name,
                rating=review.rating,
                content=review.content,
            )
        )

    nlp_ready_rows = [row for row in refined_rows if row.nlp_ready]
    excluded_rows = [row for row in refined_rows if not row.nlp_ready]

    write_csv(ALL_REFINED_CSV, refined_rows)
    write_csv(NLP_READY_CSV, nlp_ready_rows)
    write_csv(EXCLUDED_CSV, excluded_rows)

    summary = print_summary(raw_count, len(unique_rows), refined_rows)
    SUMMARY_JSON.write_text(json.dumps(summary, indent=2), encoding="utf-8")

    db.close()


if __name__ == "__main__":
    main()
