#!/usr/bin/env python3
"""
Sync the canonical review corpus into PostgreSQL.

1. Import missing MouthShut refined reviews (deduped by review_url)
2. Backfill source_review_id for Play Store / PolicyBazaar from CSVs
3. Set nlp_ready on every review using the shared quality rules

Run:
    python scripts/sync_review_corpus.py
"""

from __future__ import annotations

import csv
import sys
from pathlib import Path

csv.field_size_limit(sys.maxsize)

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from sqlalchemy import func, select

from app.constants.health_companies import HEALTH_INSURANCE_COMPANIES
from app.core.database import SessionLocal
from app.models.company import Company
from app.models.enums import InsuranceCategory, ModerationStatus
from app.models.region import Region
from app.models.review import Review
from app.models.user import User
from sqlalchemy.orm import joinedload

from app.services.nlp_ready import assess_nlp_ready, is_nlp_ready_row, parse_rating

IMPORT_USER_EMAIL = "data_import@system.local"
DEFAULT_REGION_NAME = "Pan India"

PLAY_STORE_NLP = ROOT / "data" / "processed" / "refined_reviews_nlp_ready.csv"
POLICYBAZAAR_RAW = ROOT / "data" / "raw" / "policybazaar_health_reviews.csv"
MOUTHSHUT_REFINED = ROOT / "data" / "processed" / "mouthshut_health_reviews_refined.csv"


def load_csv(path: Path) -> list[dict]:
    if not path.exists():
        return []
    return list(csv.DictReader(path.open(encoding="utf-8")))


def get_or_create_import_user(db) -> User:
    user = db.scalars(select(User).where(User.email == IMPORT_USER_EMAIL)).first()
    if not user:
        user = User(
            email=IMPORT_USER_EMAIL,
            password_hash="not-used",
            first_name="Data",
            last_name="Import",
        )
        db.add(user)
        db.flush()
    return user


def get_or_create_region(db) -> Region:
    region = db.scalars(
        select(Region).where(Region.name == DEFAULT_REGION_NAME, Region.country == "India")
    ).first()
    if not region:
        region = Region(name=DEFAULT_REGION_NAME, country="India", region_code="IN")
        db.add(region)
        db.flush()
    return region


def seed_companies(db) -> dict[str, Company]:
    company_map: dict[str, Company] = {}
    for item in HEALTH_INSURANCE_COMPANIES:
        existing = db.scalars(
            select(Company).where(
                Company.name == item.name,
                Company.category == InsuranceCategory.HEALTH,
            )
        ).first()
        if not existing:
            existing = Company(name=item.name, category=InsuranceCategory.HEALTH)
            db.add(existing)
            db.flush()
        company_map[item.name] = existing
    return company_map


def normalize_content(content: str) -> str:
    return " ".join((content or "").split())


def make_title(title: str | None, content: str) -> str:
    text = (title or content[:50]).strip()
    if len(text) > 50:
        return text[:47] + "..."
    return text


def existing_source_ids(db) -> set[tuple[str, str]]:
    rows = db.execute(
        select(Review.source, Review.source_review_id).where(Review.source_review_id.is_not(None))
    ).all()
    return {(source, source_id) for source, source_id in rows if source_id}


def existing_mouthshut_content_keys(db) -> set[str]:
    rows = db.scalars(select(Review.content).where(Review.source == "mouthshut")).all()
    return {normalize_content(content) for content in rows}


def import_mouthshut_refined(db, companies: dict[str, Company], user: User, region: Region) -> int:
    rows = load_csv(MOUTHSHUT_REFINED)
    if not rows:
        print("MouthShut refined CSV not found — skipping import.")
        return 0

    known_ids = existing_source_ids(db)
    known_content = existing_mouthshut_content_keys(db)
    imported = 0
    skipped = 0

    for row in rows:
        review_url = (row.get("review_url") or "").strip()
        company_name = row["company_name"]
        content = (row.get("content") or "").strip()
        if not content or company_name not in companies:
            skipped += 1
            continue

        content_key = normalize_content(content)
        if review_url and ("mouthshut", review_url) in known_ids:
            skipped += 1
            continue
        if content_key in known_content:
            skipped += 1
            continue

        rating = parse_rating(row, rating_key="refined_rating")
        nlp_ready = is_nlp_ready_row(row, rating_key="refined_rating")

        db.add(
            Review(
                user_id=user.id,
                company_id=companies[company_name].id,
                region_id=region.id,
                title=make_title(row.get("title"), content),
                content=content,
                rating=rating,
                source="mouthshut",
                source_review_id=review_url or None,
                nlp_ready=nlp_ready,
                moderation_status=ModerationStatus.APPROVED,
                is_verified=True,
            )
        )
        if review_url:
            known_ids.add(("mouthshut", review_url))
        known_content.add(content_key)
        imported += 1

    if skipped:
        print(f"  Skipped {skipped} duplicate or invalid MouthShut rows")
    return imported


def backfill_source_ids(db) -> tuple[int, int, int]:
    """Match existing rows to CSV external IDs to avoid future duplicate imports."""
    play_rows = load_csv(PLAY_STORE_NLP)
    pb_rows = load_csv(POLICYBAZAAR_RAW)
    ms_rows = load_csv(MOUTHSHUT_REFINED)

    play_by_content = {
        normalize_content(row.get("original_content") or row.get("cleaned_content") or ""): row
        for row in play_rows
    }
    pb_by_content = {normalize_content(row.get("content") or ""): row for row in pb_rows}
    ms_by_content = {normalize_content(row.get("content") or ""): row for row in ms_rows}

    used_ids = existing_source_ids(db)
    updated_play = 0
    updated_pb = 0
    updated_ms = 0

    reviews = db.scalars(select(Review).where(Review.source_review_id.is_(None))).all()
    for review in reviews:
        key = normalize_content(review.content)
        candidate_id: str | None = None

        if review.source == "play_store" and key in play_by_content:
            candidate_id = play_by_content[key].get("review_id")
        elif review.source == "policybazaar" and key in pb_by_content:
            candidate_id = (pb_by_content[key].get("review_url") or "").strip() or None
        elif review.source == "mouthshut" and key in ms_by_content:
            candidate_id = (ms_by_content[key].get("review_url") or "").strip() or None

        if not candidate_id:
            continue
        pair = (review.source, candidate_id)
        if pair in used_ids:
            continue

        review.source_review_id = candidate_id
        used_ids.add(pair)
        if review.source == "play_store":
            updated_play += 1
        elif review.source == "policybazaar":
            updated_pb += 1
        else:
            updated_ms += 1

    return updated_play, updated_pb, updated_ms


def backfill_nlp_ready(db) -> int:
    reviews = db.scalars(select(Review).options(joinedload(Review.company))).all()
    updated = 0
    for review in reviews:
        company_name = review.company.name if review.company else ""
        if review.source == "play_store":
            # Only the first imported row per review gets a source_review_id.
            ready = review.source_review_id is not None
        else:
            ready = assess_nlp_ready(
                content=review.content,
                company_name=company_name,
                rating=review.rating,
            )
        if review.nlp_ready != ready:
            review.nlp_ready = ready
            updated += 1
    return updated


def print_summary(db) -> None:
    total = db.scalar(select(func.count()).select_from(Review))
    nlp_ready = db.scalar(select(func.count()).select_from(Review).where(Review.nlp_ready.is_(True)))
    print(f"\n=== DATABASE SUMMARY ===")
    print(f"Total reviews:   {total}")
    print(f"NLP-ready:       {nlp_ready}")
    print()

    by_source = db.execute(
        select(Review.source, func.count())
        .group_by(Review.source)
        .order_by(Review.source)
    ).all()
    print("By source (all / nlp_ready):")
    for source, count in by_source:
        ready = db.scalar(
            select(func.count())
            .select_from(Review)
            .where(Review.source == source, Review.nlp_ready.is_(True))
        )
        print(f"  {source}: {count} total, {ready} nlp_ready")

    print()
    rows = db.execute(
        select(Company.name, Review.source, func.count())
        .join(Company, Review.company_id == Company.id)
        .where(Review.nlp_ready.is_(True))
        .group_by(Company.name, Review.source)
        .order_by(Company.name, Review.source)
    ).all()
    print("NLP-ready by insurer:")
    for name, source, count in rows:
        print(f"  {name} | {source} | {count}")


def main() -> None:
    db = SessionLocal()
    try:
        user = get_or_create_import_user(db)
        region = get_or_create_region(db)
        companies = seed_companies(db)

        print("Importing missing MouthShut refined reviews...")
        imported = import_mouthshut_refined(db, companies, user, region)
        db.flush()
        print(f"  Imported {imported} new MouthShut reviews")

        print("Backfilling source_review_id from CSVs...")
        play_ids, pb_ids, ms_ids = backfill_source_ids(db)
        db.flush()
        print(f"  Play Store IDs updated: {play_ids}")
        print(f"  PolicyBazaar IDs updated: {pb_ids}")
        print(f"  MouthShut IDs updated: {ms_ids}")

        print("Recomputing nlp_ready for all reviews...")
        updated = backfill_nlp_ready(db)

        db.commit()
        print(f"  nlp_ready flags updated: {updated}")
        print_summary(db)

    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    main()
