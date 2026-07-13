#!/usr/bin/env python3
"""
Align PostgreSQL reviews.nlp_ready with the canonical CSV corpus.

Default: dry-run only (no DB writes).
Apply changes only with: python scripts/align_corpus_to_csv.py --apply

Canonical sources (same as run_gemini_corpus.py):
  - data/processed/refined_reviews_nlp_ready.csv
  - data/raw/policybazaar_health_reviews.csv
  - data/processed/mouthshut_health_reviews_refined.csv
  - data/raw/insurancedekho_health_reviews.csv
  - data/raw/reddit_health_reviews.csv
"""

from __future__ import annotations

import argparse
import csv
import sys
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path
from uuid import UUID

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

csv.field_size_limit(sys.maxsize)

from sqlalchemy import select

from app.core.database import SessionLocal
from app.models.review import Review
from app.services.nlp_ready import is_nlp_ready_row

PLAY_STORE_NLP = ROOT / "data" / "processed" / "refined_reviews_nlp_ready.csv"
POLICYBAZAAR_RAW = ROOT / "data" / "raw" / "policybazaar_health_reviews.csv"
MOUTHSHUT_REFINED = ROOT / "data" / "processed" / "mouthshut_health_reviews_refined.csv"
INSURANCEDEKHO_RAW = ROOT / "data" / "raw" / "insurancedekho_health_reviews.csv"
REDDIT_RAW = ROOT / "data" / "raw" / "reddit_health_reviews.csv"

SOURCES = ("play_store", "policybazaar", "mouthshut", "insurancedekho", "reddit")


@dataclass
class CanonicalRow:
    source: str
    canonical_key: str
    content_key: str
    company_name: str
    row_index: int


@dataclass
class MatchResult:
    canonical: CanonicalRow
    review_id: UUID | None = None
    match_method: str = ""
    ambiguous_review_ids: list[UUID] = field(default_factory=list)


def load_csv(path: Path) -> list[dict]:
    if not path.exists():
        return []
    return list(csv.DictReader(path.open(encoding="utf-8")))


def normalize_content(content: str) -> str:
    return " ".join((content or "").split())


def csv_content(row: dict, *, source: str) -> str:
    if source == "play_store":
        return (row.get("original_content") or row.get("cleaned_content") or "").strip()
    return (row.get("content") or "").strip()


def load_canonical_corpus() -> list[CanonicalRow]:
    corpus: list[CanonicalRow] = []

    for index, row in enumerate(load_csv(PLAY_STORE_NLP), start=1):
        if not is_nlp_ready_row(row):
            continue
        key = (row.get("review_id") or "").strip()
        corpus.append(
            CanonicalRow(
                source="play_store",
                canonical_key=key,
                content_key=normalize_content(csv_content(row, source="play_store")),
                company_name=(row.get("company_name") or "").strip(),
                row_index=index,
            )
        )

    for index, row in enumerate(load_csv(POLICYBAZAAR_RAW), start=1):
        if not is_nlp_ready_row(row):
            continue
        key = (row.get("review_url") or "").strip()
        corpus.append(
            CanonicalRow(
                source="policybazaar",
                canonical_key=key,
                content_key=normalize_content(csv_content(row, source="policybazaar")),
                company_name=(row.get("company_name") or "").strip(),
                row_index=index,
            )
        )

    for index, row in enumerate(load_csv(MOUTHSHUT_REFINED), start=1):
        if not is_nlp_ready_row(row, rating_key="refined_rating"):
            continue
        key = (row.get("review_url") or "").strip()
        corpus.append(
            CanonicalRow(
                source="mouthshut",
                canonical_key=key,
                content_key=normalize_content(csv_content(row, source="mouthshut")),
                company_name=(row.get("company_name") or "").strip(),
                row_index=index,
            )
        )

    for index, row in enumerate(load_csv(INSURANCEDEKHO_RAW), start=1):
        if not is_nlp_ready_row(row):
            continue
        key = (row.get("review_url") or "").strip()
        corpus.append(
            CanonicalRow(
                source="insurancedekho",
                canonical_key=key,
                content_key=normalize_content(csv_content(row, source="insurancedekho")),
                company_name=(row.get("company_name") or "").strip(),
                row_index=index,
            )
        )

    for index, row in enumerate(load_csv(REDDIT_RAW), start=1):
        if not is_nlp_ready_row(row):
            continue
        key = (row.get("review_url") or row.get("post_url") or "").strip()
        corpus.append(
            CanonicalRow(
                source="reddit",
                canonical_key=key,
                content_key=normalize_content(csv_content(row, source="reddit")),
                company_name=(row.get("company_name") or "").strip(),
                row_index=index,
            )
        )

    return corpus


def build_db_indexes(reviews: list[Review]) -> tuple[
    dict[tuple[str, str], list[Review]],
    dict[tuple[str, str], list[Review]],
]:
    by_source_id: dict[tuple[str, str], list[Review]] = defaultdict(list)
    by_source_content: dict[tuple[str, str], list[Review]] = defaultdict(list)

    for review in reviews:
        source = review.source or ""
        if review.source_review_id:
            by_source_id[(source, review.source_review_id.strip())].append(review)
        content_key = normalize_content(review.content)
        if content_key:
            by_source_content[(source, content_key)].append(review)

    return by_source_id, by_source_content


def match_canonical_to_db(
    corpus: list[CanonicalRow],
    by_source_id: dict[tuple[str, str], list[Review]],
    by_source_content: dict[tuple[str, str], list[Review]],
) -> tuple[list[MatchResult], list[dict], list[dict]]:
    results: list[MatchResult] = []
    duplicate_db_keys: list[dict] = []
    seen_db_ids: dict[UUID, list[CanonicalRow]] = defaultdict(list)

    for key, rows in by_source_id.items():
        if len(rows) > 1:
            duplicate_db_keys.append(
                {
                    "kind": "db_duplicate_source_review_id",
                    "source": key[0],
                    "key": key[1],
                    "review_ids": [str(r.id) for r in rows],
                }
            )
    for key, rows in by_source_content.items():
        if len(rows) > 1:
            duplicate_db_keys.append(
                {
                    "kind": "db_duplicate_content",
                    "source": key[0],
                    "content_preview": key[1][:80],
                    "review_ids": [str(r.id) for r in rows],
                }
            )

    for canonical in corpus:
        result = MatchResult(canonical=canonical)

        if canonical.canonical_key:
            id_matches = by_source_id.get((canonical.source, canonical.canonical_key), [])
            if len(id_matches) == 1:
                result.review_id = id_matches[0].id
                result.match_method = "id"
            elif len(id_matches) > 1:
                result.ambiguous_review_ids = [r.id for r in id_matches]
                result.match_method = "ambiguous_id"
                results.append(result)
                continue

        if result.review_id is None and canonical.content_key:
            content_matches = by_source_content.get((canonical.source, canonical.content_key), [])
            if len(content_matches) == 1:
                result.review_id = content_matches[0].id
                result.match_method = "content"
            elif len(content_matches) > 1:
                result.ambiguous_review_ids = [r.id for r in content_matches]
                result.match_method = "ambiguous_content"

        if result.review_id is not None:
            seen_db_ids[result.review_id].append(canonical)

        results.append(result)

    canonical_collisions = [
        {
            "review_id": str(review_id),
            "canonical_rows": [
                {
                    "source": c.source,
                    "canonical_key": c.canonical_key or "(empty)",
                    "company_name": c.company_name,
                    "csv_row": c.row_index,
                }
                for c in canon_list
            ],
        }
        for review_id, canon_list in seen_db_ids.items()
        if len(canon_list) > 1
    ]

    return results, duplicate_db_keys, canonical_collisions


def count_by_source(reviews: list[Review], *, nlp_ready: bool) -> dict[str, int]:
    counts = {source: 0 for source in SOURCES}
    for review in reviews:
        if review.nlp_ready is nlp_ready and review.source in counts:
            counts[review.source] += 1
    return counts


def safe_print(text: str) -> None:
    """Print safely on Windows consoles that lack full Unicode support."""
    try:
        print(text)
    except UnicodeEncodeError:
        print(text.encode("ascii", errors="replace").decode("ascii"))


def print_report(
    *,
    reviews: list[Review],
    corpus: list[CanonicalRow],
    match_results: list[MatchResult],
    duplicate_db_keys: list[dict],
    canonical_collisions: list[dict],
    apply: bool,
) -> None:
    matched_ids = {r.review_id for r in match_results if r.review_id is not None}
    unmatched_canonical = [r for r in match_results if r.review_id is None and not r.ambiguous_review_ids]
    ambiguous = [r for r in match_results if r.ambiguous_review_ids]

    current_true = count_by_source(reviews, nlp_ready=True)
    proposed_true = {source: 0 for source in SOURCES}
    for review in reviews:
        if review.id in matched_ids and review.source in proposed_true:
            proposed_true[review.source] += 1

    true_to_false: list[Review] = []
    false_to_true: list[Review] = []
    for review in reviews:
        should_be_ready = review.id in matched_ids
        if review.nlp_ready and not should_be_ready:
            true_to_false.append(review)
        elif not review.nlp_ready and should_be_ready:
            false_to_true.append(review)

    def breakdown(rows: list[Review]) -> dict[str, int]:
        counts = {source: 0 for source in SOURCES}
        for row in rows:
            if row.source in counts:
                counts[row.source] += 1
        return counts

    safe_print("=" * 60)
    safe_print("CORPUS ALIGNMENT REPORT" + (" [DRY RUN]" if not apply else " [APPLY]"))
    safe_print("=" * 60)

    safe_print("\n1) Canonical CSV corpus (nlp-ready rows only)")
    canon_by_source = {source: 0 for source in SOURCES}
    for row in corpus:
        canon_by_source[row.source] += 1
    for source in SOURCES:
        safe_print(f"  {source}: {canon_by_source[source]}")
    safe_print(f"  TOTAL: {len(corpus)}")

    safe_print("\n2) Current DB nlp_ready=true by source")
    for source in SOURCES:
        safe_print(f"  {source}: {current_true[source]}")
    safe_print(f"  TOTAL: {sum(current_true.values())}")

    safe_print("\n3) Proposed DB nlp_ready=true by source (after alignment)")
    for source in SOURCES:
        safe_print(f"  {source}: {proposed_true[source]}")
    safe_print(f"  TOTAL: {sum(proposed_true.values())}")

    safe_print("\n4) Flag changes")
    safe_print(f"  true -> false: {len(true_to_false)}")
    for source in SOURCES:
        safe_print(f"    {source}: {breakdown(true_to_false)[source]}")
    safe_print(f"  false -> true: {len(false_to_true)}")
    for source in SOURCES:
        safe_print(f"    {source}: {breakdown(false_to_true)[source]}")

    safe_print(f"\n5) Expected final active corpus count: {len(matched_ids)}")

    safe_print(f"\n6) Unmatched canonical CSV rows: {len(unmatched_canonical)}")
    for item in unmatched_canonical[:20]:
        c = item.canonical
        preview = c.content_key[:60] + ("..." if len(c.content_key) > 60 else "")
        safe_print(
            f"  - {c.source} | row {c.row_index} | {c.company_name} | "
            f"key={c.canonical_key or '(empty)'} | content={preview}"
        )
    if len(unmatched_canonical) > 20:
        safe_print(f"  ... and {len(unmatched_canonical) - 20} more")

    safe_print(f"\n7) Ambiguous canonical matches (not applied): {len(ambiguous)}")
    for item in ambiguous[:10]:
        c = item.canonical
        safe_print(
            f"  - {c.source} | row {c.row_index} | method={item.match_method} | "
            f"db_ids={', '.join(str(i) for i in item.ambiguous_review_ids)}"
        )

    safe_print("\n8) Duplicate / collision issues in DB or corpus")
    safe_print(f"  DB duplicate keys: {len(duplicate_db_keys)}")
    for item in duplicate_db_keys[:10]:
        kind = item["kind"]
        source = item["source"]
        preview = item.get("content_preview") or item.get("key", "")
        count = len(item.get("review_ids", []))
        safe_print(f"  - {kind} | {source} | {preview[:60]} | {count} db rows")
    safe_print(f"  Multiple canonical rows -> one DB row: {len(canonical_collisions)}")
    for item in canonical_collisions[:10]:
        safe_print(f"  - review_id={item['review_id']} | canonical_rows={len(item['canonical_rows'])}")

    if not apply:
        safe_print("\nNo database changes made (dry run).")
        safe_print("To apply: python scripts/align_corpus_to_csv.py --apply")
    else:
        safe_print(f"\nApplied: {len(true_to_false)} demotions, {len(false_to_true)} promotions.")


def apply_changes(
    db,
    reviews: list[Review],
    matched_ids: set[UUID],
) -> None:
    for review in reviews:
        should_be_ready = review.id in matched_ids
        if review.nlp_ready != should_be_ready:
            review.nlp_ready = should_be_ready
    db.commit()


def main() -> None:
    parser = argparse.ArgumentParser(description="Align reviews.nlp_ready to canonical CSV corpus.")
    parser.add_argument(
        "--apply",
        action="store_true",
        help="Write nlp_ready changes to PostgreSQL (default: dry run only).",
    )
    args = parser.parse_args()

    corpus = load_canonical_corpus()
    if not corpus:
        print("No canonical corpus rows found. Check CSV paths.")
        sys.exit(1)

    db = SessionLocal()
    try:
        reviews = db.scalars(select(Review)).all()
        by_source_id, by_source_content = build_db_indexes(reviews)
        match_results, duplicate_db_keys, canonical_collisions = match_canonical_to_db(
            corpus, by_source_id, by_source_content
        )

        matched_ids = {r.review_id for r in match_results if r.review_id is not None}

        print_report(
            reviews=reviews,
            corpus=corpus,
            match_results=match_results,
            duplicate_db_keys=duplicate_db_keys,
            canonical_collisions=canonical_collisions,
            apply=args.apply,
        )

        if args.apply:
            apply_changes(db, reviews, matched_ids)

    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    main()
