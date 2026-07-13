"""Load NLP-ready review rows from all canonical CSV sources."""

from __future__ import annotations

import csv
import hashlib
import json
import sys
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

csv.field_size_limit(sys.maxsize)

from app.services.nlp_ready import is_nlp_ready_row

PLAY_STORE_NLP = ROOT / "data" / "processed" / "refined_reviews_nlp_ready.csv"
POLICYBAZAAR_RAW = ROOT / "data" / "raw" / "policybazaar_health_reviews.csv"
MOUTHSHUT_REFINED = ROOT / "data" / "processed" / "mouthshut_health_reviews_refined.csv"
INSURANCEDEKHO_RAW = ROOT / "data" / "raw" / "insurancedekho_health_reviews.csv"
FREEZE_JSON = ROOT / "data" / "processed" / "gemini_corpus_freeze.json"

CANONICAL_SOURCES: tuple[str, ...] = (
    "play_store",
    "policybazaar",
    "mouthshut",
    "insurancedekho",
)


@dataclass(frozen=True)
class CanonicalReview:
    source: str
    review_key: str
    company_name: str
    row: dict


def _load_csv(path: Path) -> list[dict]:
    if not path.exists():
        return []
    return list(csv.DictReader(path.open(encoding="utf-8")))


def _normalize_content(content: str) -> str:
    return " ".join((content or "").split())


def _content_for_row(row: dict, *, source: str) -> str:
    if source == "play_store":
        return (row.get("original_content") or row.get("cleaned_content") or "").strip()
    title = (row.get("title") or "").strip()
    body = (row.get("content") or "").strip()
    return f"{title} {body}".strip() if title and body else body or title


def review_key_for_row(row: dict, *, source: str) -> str:
    if source == "play_store":
        key = (row.get("review_id") or "").strip()
        if key:
            return key
    url = (row.get("review_url") or row.get("post_url") or "").strip()
    if url:
        return url
    content = _normalize_content(_content_for_row(row, source=source))
    company = (row.get("company_name") or "").strip()
    digest = hashlib.sha256(f"{source}|{company}|{content}".encode()).hexdigest()[:16]
    return f"{source}:{digest}"


def load_frozen_review_keys() -> set[str] | None:
    if not FREEZE_JSON.exists():
        return None
    payload = json.loads(FREEZE_JSON.read_text(encoding="utf-8"))
    if not payload.get("frozen"):
        return None
    keys = {str(key).strip() for key in payload.get("review_keys", []) if str(key).strip()}
    return keys or None


def load_canonical_reviews() -> list[CanonicalReview]:
    """Return deduplicated NLP-ready reviews from all configured CSV sources."""
    reviews: list[CanonicalReview] = []
    seen: set[str] = set()

    for index, row in enumerate(_load_csv(PLAY_STORE_NLP), start=1):
        if not is_nlp_ready_row(row):
            continue
        key = review_key_for_row(row, source="play_store")
        if key in seen:
            continue
        seen.add(key)
        reviews.append(
            CanonicalReview(
                source="play_store",
                review_key=key,
                company_name=(row.get("company_name") or "").strip(),
                row=row,
            )
        )

    for row in _load_csv(POLICYBAZAAR_RAW):
        if not is_nlp_ready_row(row):
            continue
        key = review_key_for_row(row, source="policybazaar")
        if key in seen:
            continue
        seen.add(key)
        reviews.append(
            CanonicalReview(
                source="policybazaar",
                review_key=key,
                company_name=(row.get("company_name") or "").strip(),
                row=row,
            )
        )

    for row in _load_csv(MOUTHSHUT_REFINED):
        if not is_nlp_ready_row(row, rating_key="refined_rating"):
            continue
        key = review_key_for_row(row, source="mouthshut")
        if key in seen:
            continue
        seen.add(key)
        reviews.append(
            CanonicalReview(
                source="mouthshut",
                review_key=key,
                company_name=(row.get("company_name") or "").strip(),
                row=row,
            )
        )

    for row in _load_csv(INSURANCEDEKHO_RAW):
        if not is_nlp_ready_row(row):
            continue
        key = review_key_for_row(row, source="insurancedekho")
        if key in seen:
            continue
        seen.add(key)
        reviews.append(
            CanonicalReview(
                source="insurancedekho",
                review_key=key,
                company_name=(row.get("company_name") or "").strip(),
                row=row,
            )
        )

    frozen = load_frozen_review_keys()
    if frozen is not None:
        reviews = [review for review in reviews if review.review_key in frozen]

    return reviews


def corpus_source_counts(reviews: list[CanonicalReview] | None = None) -> dict[str, int]:
    rows = reviews if reviews is not None else load_canonical_reviews()
    counts: dict[str, int] = {source: 0 for source in CANONICAL_SOURCES}
    for review in rows:
        counts[review.source] = counts.get(review.source, 0) + 1
    return counts
