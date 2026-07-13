"""
Remove duplicate review rows from PostgreSQL.

Keeps the oldest row (by created_at, then id) per (source, company, normalized content).
Optionally drops rows not present in a raw CSV (for mouthshut/policybazaar sync).

Run:
    python scripts/dedupe_db_reviews.py
    python scripts/dedupe_db_reviews.py --source play_store
    python scripts/dedupe_db_reviews.py --source mouthshut --sync-raw data/raw/mouthshut_health_reviews.csv
"""

from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from sqlalchemy import delete
from sqlalchemy.orm import joinedload

from app.core.database import SessionLocal
from app.models.review import Review
from app.services.review_dedupe import content_dedupe_key

csv.field_size_limit(sys.maxsize)


def load_raw_index(raw_csv: Path, *, default_source: str) -> tuple[set[tuple[str, str, str]], set[tuple[str, str]]]:
    content_keys: set[tuple[str, str, str]] = set()
    url_ids: set[tuple[str, str]] = set()
    if not raw_csv.exists():
        return content_keys, url_ids

    for row in csv.DictReader(raw_csv.open(encoding="utf-8")):
        company = (row.get("company_name") or "").strip()
        source = (row.get("source") or default_source).strip()
        content = (row.get("content") or "").strip()
        if company and content:
            content_keys.add(content_dedupe_key(source=source, company_name=company, content=content))
        url = (row.get("review_url") or row.get("review_id") or "").strip()
        if url:
            url_ids.add((source, url))

    return content_keys, url_ids


def row_in_raw(
    review: Review,
    *,
    company_name: str,
    raw_content_keys: set[tuple[str, str, str]],
    raw_url_ids: set[tuple[str, str]],
) -> bool:
    key = content_dedupe_key(
        source=review.source,
        company_name=company_name,
        content=review.content,
    )
    if key in raw_content_keys:
        return True
    url = (review.source_review_id or "").strip()
    return bool(url and (review.source, url) in raw_url_ids)


def dedupe_source(
    db,
    *,
    source: str,
    sync_raw: Path | None = None,
    dry_run: bool = False,
) -> tuple[int, int]:
    rows = (
        db.query(Review)
        .filter(Review.source == source)
        .options(joinedload(Review.company))
        .order_by(Review.created_at, Review.id)
        .all()
    )

    raw_content_keys: set[tuple[str, str, str]] | None = None
    raw_url_ids: set[tuple[str, str]] | None = None
    if sync_raw is not None:
        raw_content_keys, raw_url_ids = load_raw_index(sync_raw, default_source=source)

    seen: set[tuple[str, str, str]] = set()
    delete_ids: list = []

    for review in rows:
        company_name = review.company.name
        key = content_dedupe_key(
            source=review.source,
            company_name=company_name,
            content=review.content,
        )

        if raw_content_keys is not None and not row_in_raw(
            review,
            company_name=company_name,
            raw_content_keys=raw_content_keys,
            raw_url_ids=raw_url_ids or set(),
        ):
            delete_ids.append(review.id)
            continue

        if key in seen:
            delete_ids.append(review.id)
            continue
        seen.add(key)

    if delete_ids and not dry_run:
        db.execute(delete(Review).where(Review.id.in_(delete_ids)))
        db.commit()

    return len(rows), len(delete_ids)


def main() -> None:
    parser = argparse.ArgumentParser(description="Deduplicate review rows in PostgreSQL")
    parser.add_argument(
        "--source",
        action="append",
        help="Limit to source(s): play_store, mouthshut, policybazaar",
    )
    parser.add_argument(
        "--sync-raw",
        type=Path,
        help="Delete DB rows not present in this raw CSV (mouthshut/policybazaar)",
    )
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    sources = args.source or ["play_store", "mouthshut", "policybazaar"]
    db = SessionLocal()
    try:
        total_before = 0
        total_deleted = 0
        for source in sources:
            sync_raw = None
            if args.sync_raw and source in {"mouthshut", "policybazaar"}:
                sync_raw = args.sync_raw
            before, deleted = dedupe_source(
                db,
                source=source,
                sync_raw=sync_raw,
                dry_run=args.dry_run,
            )
            total_before += before
            total_deleted += deleted
            action = "would delete" if args.dry_run else "deleted"
            print(f"{source}: {before} rows, {action} {deleted} duplicates/stale")
        print(f"Total: {total_before} rows, {'would delete' if args.dry_run else 'deleted'} {total_deleted}")
    finally:
        db.close()


if __name__ == "__main__":
    main()
