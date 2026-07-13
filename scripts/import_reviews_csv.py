"""
Import reviews from any collected CSV into PostgreSQL.

Supports Play Store and MouthShut CSV files.

Run:
    python scripts/import_reviews_csv.py data/raw/mouthshut_health_reviews.csv
    python scripts/import_reviews_csv.py data/raw/playstore_health_reviews.csv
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
from app.services.nlp_ready import is_nlp_ready_row, parse_rating
from app.services.review_dedupe import content_dedupe_key

IMPORT_USER_EMAIL = "data_import@system.local"
DEFAULT_REGION_NAME = "Pan India"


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


def import_csv(csv_path: Path) -> None:
    if not csv_path.exists():
        print(f"CSV not found: {csv_path}")
        sys.exit(1)

    db = SessionLocal()
    try:
        user = get_or_create_import_user(db)
        region = get_or_create_region(db)
        companies = seed_companies(db)
        imported = 0
        skipped = 0

        known_ids = {
            (source, source_id)
            for source, source_id in db.execute(
                select(Review.source, Review.source_review_id).where(
                    Review.source_review_id.is_not(None)
                )
            ).all()
            if source_id
        }

        known_content = {
            content_dedupe_key(
                source=source,
                company_name=company_name,
                content=content,
            )
            for source, company_name, content in db.execute(
                select(Review.source, Company.name, Review.content)
                .join(Company, Review.company_id == Company.id)
            ).all()
        }
        batch_content: set[tuple[str, str, str]] = set()

        with csv_path.open(encoding="utf-8", newline="") as handle:
            for row in csv.DictReader(handle):
                content = (row.get("content") or "").strip()
                if not content:
                    skipped += 1
                    continue

                company_name = row["company_name"]
                if company_name not in companies:
                    print(f"Skipping unknown company: {company_name}")
                    skipped += 1
                    continue

                source = (row.get("source") or "unknown").strip()
                source_review_id = (
                    (row.get("review_url") or row.get("review_id") or "").strip() or None
                )
                if source_review_id and (source, source_review_id) in known_ids:
                    skipped += 1
                    continue

                content_key = content_dedupe_key(
                    source=source,
                    company_name=company_name,
                    content=content,
                )
                if content_key in known_content or content_key in batch_content:
                    skipped += 1
                    continue

                title = (row.get("title") or content[:50]).strip()
                if len(title) > 50:
                    title = title[:47] + "..."

                rating_key = "refined_rating" if source == "mouthshut" else "rating"
                rating = parse_rating(row, rating_key=rating_key)
                nlp_ready = is_nlp_ready_row(row, rating_key=rating_key)

                db.add(
                    Review(
                        user_id=user.id,
                        company_id=companies[company_name].id,
                        region_id=region.id,
                        title=title,
                        content=content,
                        rating=rating,
                        source=source,
                        source_review_id=source_review_id,
                        nlp_ready=nlp_ready,
                        moderation_status=ModerationStatus.APPROVED,
                        is_verified=True,
                    )
                )
                if source_review_id:
                    known_ids.add((source, source_review_id))
                known_content.add(content_key)
                batch_content.add(content_key)
                imported += 1

        db.commit()
        print(f"SUCCESS: imported {imported} reviews from {csv_path}")
        if skipped:
            print(f"Skipped rows: {skipped}")

        print("\nTotals in database:")
        for name, company in companies.items():
            count = db.scalar(
                select(func.count()).select_from(Review).where(Review.company_id == company.id)
            )
            print(f"  {name}: {count}")

    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def main() -> None:
    if len(sys.argv) < 2:
        print("Usage: python scripts/import_reviews_csv.py <path-to-csv>")
        sys.exit(1)

    import_csv(Path(sys.argv[1]))


if __name__ == "__main__":
    main()
