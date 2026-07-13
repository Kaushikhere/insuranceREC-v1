#!/usr/bin/env python3
"""
Prune review CSVs (and Play Store DB rows) to the frozen Gemini key set only.

Run after freeze_gemini_corpus.py when you want on-disk data to match the frozen
534-review baseline and drop v3 expansion leftovers.

Run:
    python scripts/prune_to_frozen_corpus.py
    python scripts/prune_to_frozen_corpus.py --dry-run
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

csv.field_size_limit(sys.maxsize)

from sqlalchemy import delete

from app.core.database import SessionLocal
from app.models.review import Review
from app.services.corpus_loader import (
    INSURANCEDEKHO_RAW,
    MOUTHSHUT_REFINED,
    PLAY_STORE_NLP,
    POLICYBAZAAR_RAW,
    review_key_for_row,
)
from app.services.nlp_ready import is_nlp_ready_row

FREEZE_JSON = ROOT / "data" / "processed" / "gemini_corpus_freeze.json"
PLAYSTORE_RAW = ROOT / "data" / "raw" / "playstore_health_reviews.csv"
REDDIT_RAW = ROOT / "data" / "raw" / "reddit_health_reviews.csv"
REFINED_ALL = ROOT / "data" / "processed" / "refined_reviews_all.csv"
REFINED_EXCLUDED = ROOT / "data" / "processed" / "refined_reviews_excluded.csv"


def load_frozen_keys() -> set[str]:
    if not FREEZE_JSON.exists():
        print(f"Missing {FREEZE_JSON}. Run freeze_gemini_corpus.py first.")
        sys.exit(1)
    payload = json.loads(FREEZE_JSON.read_text(encoding="utf-8"))
    return {str(key).strip() for key in payload.get("review_keys", []) if str(key).strip()}


def write_csv(path: Path, rows: list[dict]) -> None:
    if not rows:
        if path.exists():
            path.unlink()
        return
    fieldnames = list(rows[0].keys())
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def prune_rows(
    rows: list[dict],
    *,
    source: str,
    frozen: set[str],
    rating_key: str = "rating",
) -> tuple[list[dict], int]:
    kept: list[dict] = []
    for row in rows:
        if source == "mouthshut" and not is_nlp_ready_row(row, rating_key="refined_rating"):
            continue
        elif source != "mouthshut" and source != "play_store" and not is_nlp_ready_row(row, rating_key=rating_key):
            continue
        elif source == "play_store" and not is_nlp_ready_row(row):
            continue
        key = review_key_for_row(row, source=source)
        if key in frozen:
            kept.append(row)
    return kept, len(rows) - len(kept)


def prune_play_store_nlp(rows: list[dict], frozen: set[str]) -> tuple[list[dict], int]:
    kept = [row for row in rows if is_nlp_ready_row(row) and (row.get("review_id") or "").strip() in frozen]
    return kept, len(rows) - len(kept)


def prune_play_store_raw(rows: list[dict], kept_nlp: list[dict]) -> tuple[list[dict], int]:
    """Keep raw Play Store rows whose content matches a kept NLP row."""
    from app.services.review_dedupe import normalize_review_content

    content_keys = {
        (
            (row.get("company_name") or "").strip(),
            normalize_review_content(row.get("original_content") or row.get("cleaned_content") or ""),
        )
        for row in kept_nlp
    }
    kept: list[dict] = []
    for row in rows:
        key = (
            (row.get("company_name") or "").strip(),
            normalize_review_content(row.get("content") or ""),
        )
        if key in content_keys:
            kept.append(row)
    return kept, len(rows) - len(kept)


def prune_db_play_store(frozen: set[str], *, dry_run: bool) -> int:
    from uuid import UUID

    db = SessionLocal()
    try:
        play_ids: list[UUID] = []
        for key in frozen:
            try:
                play_ids.append(UUID(key))
            except ValueError:
                continue
        if not play_ids:
            return 0
        if dry_run:
            total = db.query(Review).filter(Review.source == "play_store").count()
            return max(0, total - len(play_ids))
        result = db.execute(
            delete(Review).where(
                Review.source == "play_store",
                Review.id.notin_(play_ids),
            )
        )
        db.commit()
        return result.rowcount or 0
    finally:
        db.close()


def main() -> None:
    parser = argparse.ArgumentParser(description="Prune review data to frozen Gemini keys.")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    frozen = load_frozen_keys()
    print(f"Frozen review keys: {len(frozen)}")

    tasks: list[tuple[str, Path, str]] = [
        ("policybazaar", POLICYBAZAAR_RAW, "rating"),
        ("mouthshut", MOUTHSHUT_REFINED, "refined_rating"),
        ("insurancedekho", INSURANCEDEKHO_RAW, "rating"),
    ]

    nlp_rows = list(csv.DictReader(PLAY_STORE_NLP.open(encoding="utf-8"))) if PLAY_STORE_NLP.exists() else []
    kept_nlp, removed_nlp = prune_play_store_nlp(nlp_rows, frozen)
    print(f"play_store NLP: {len(nlp_rows)} -> {len(kept_nlp)} ({removed_nlp} removed)")
    if not args.dry_run:
        write_csv(PLAY_STORE_NLP, kept_nlp)

    if PLAYSTORE_RAW.exists():
        raw_rows = list(csv.DictReader(PLAYSTORE_RAW.open(encoding="utf-8")))
        kept_raw, removed_raw = prune_play_store_raw(raw_rows, kept_nlp)
        print(f"play_store raw: {len(raw_rows)} -> {len(kept_raw)} ({removed_raw} removed)")
        if not args.dry_run:
            write_csv(PLAYSTORE_RAW, kept_raw)

    for source, path, rating_key in tasks:
        if not path.exists():
            continue
        rows = list(csv.DictReader(path.open(encoding="utf-8")))
        kept, removed = prune_rows(rows, source=source, frozen=frozen, rating_key=rating_key)
        print(f"{source}: {len(rows)} -> {len(kept)} ({removed} removed)")
        if not args.dry_run:
            write_csv(path, kept)

    db_removed = prune_db_play_store(frozen, dry_run=args.dry_run)
    print(f"play_store DB rows removed: {db_removed}")

    extras = [
        ROOT / "data" / "raw" / "playstore_health_reviews.csv.bak",
        REDDIT_RAW,
        REFINED_ALL,
        REFINED_EXCLUDED,
    ]
    for path in extras:
        if path.exists():
            if path == REDDIT_RAW:
                rows = list(csv.DictReader(path.open(encoding="utf-8")))
                if rows:
                    continue
            print(f"delete {path.name}")
            if not args.dry_run:
                path.unlink()

    if not args.dry_run:
        print("Done. Frozen corpus is the only active review data on disk.")


if __name__ == "__main__":
    main()
