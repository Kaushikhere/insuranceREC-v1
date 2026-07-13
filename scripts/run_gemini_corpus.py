#!/usr/bin/env python3
"""
Score canonical NLP-ready reviews with Gemini and rebuild frozen baseline (v3).

Default: score only reviews not already present in the v3 corpus (delta mode).
Use --full to rescore every canonical review (slow; uses Gemini quota).

Run:
    python scripts/run_gemini_corpus.py
    python scripts/run_gemini_corpus.py --dry-run
    python scripts/run_gemini_corpus.py --full
    python scripts/run_gemini_corpus.py --company "Star Health"

Outputs:
    data/processed/gemini_review_aspect_sentiments_v3_rescored.csv
    data/processed/gemini_insurer_aspect_sentiment_v3_rescored.csv
    data/processed/review_baseline_frozen.csv
    data/processed/insurer_aspect_evidence_audit.csv
"""

from __future__ import annotations

import argparse
import csv
import sys
import time
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.constants.canonical_aspects import ALL_ASPECTS, CANONICAL_ASPECT_LABELS, CanonicalAspect
from app.constants.sentiment_policy import (
    EVIDENCE_AUDIT,
    FROZEN_REVIEW_BASELINE,
    PRIMARY_ASPECT_SENTIMENTS,
    PRIMARY_INSURER_AGGREGATE,
    processed_path,
)
from app.services.aspect_organizer import aspect_match_reasons, organize_review
from app.services.aspect_snippet import extract_aspect_snippet
from app.services.corpus_loader import CanonicalReview, corpus_source_counts, load_canonical_reviews
from app.services.llm_sentiment import active_llm_model, analyze_aspect_snippet
from app.services.roberta_sentiment import analyze_text, signed_score

V3_CORPUS = processed_path(ROOT, "gemini_review_aspect_sentiments_v3_rescored.csv")
V3_AGGREGATE = processed_path(ROOT, "gemini_insurer_aspect_sentiment_v3_rescored.csv")

CORPUS_FIELDS = [
    "review_key",
    "company_name",
    "source",
    "star_rating",
    "aspect",
    "aspect_label",
    "snippet_preview",
    "match_reasons",
    "schema_version",
    "roberta_sentiment_label",
    "roberta_sentiment_score",
    "roberta_signed_score",
    "gemini_sentiment_label",
    "gemini_intensity",
    "gemini_confidence",
    "gemini_signed_score",
    "gemini_reason",
    "gemini_model",
    "llm_provider",
    "roberta_gemini_agree",
]

AGGREGATE_FIELDS = [
    "insurer",
    "aspect",
    "aspect_label",
    "review_aspect_count",
    "avg_signed_score",
    "backend",
    "schema_version",
    "model",
]

AUDIT_FIELDS = ["insurer", "aspect", "aspect_label", "review_score", "n", "evidence_status"]


def safe_print(text: str) -> None:
    encoding = sys.stdout.encoding or "utf-8"
    print(text.encode(encoding, errors="replace").decode(encoding), flush=True)


def load_existing_keys(path: Path) -> set[str]:
    if not path.exists():
        return set()
    keys: set[str] = set()
    with path.open(encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            key = (row.get("review_key") or "").strip()
            if key:
                keys.add(key)
    return keys


def load_existing_rows(path: Path) -> list[dict]:
    if not path.exists():
        return []
    with path.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def build_aspect_rows(review: CanonicalReview) -> list[dict]:
    organized = organize_review(review.row, source=review.source)
    text = f"{organized.title} {organized.content}".strip()
    reasons_by_aspect = aspect_match_reasons(review.row, source=review.source)
    overall = analyze_text(text)
    rating_raw = (
        review.row.get("rating")
        or review.row.get("refined_rating")
        or review.row.get("listing_rating")
        or 3
    )
    star_rating = int(float(rating_raw))

    rows: list[dict] = []
    for aspect in organized.aspects:
        snippet = extract_aspect_snippet(text, aspect, company_name=organized.company_name)
        llm = analyze_aspect_snippet(
            snippet=snippet,
            aspect_label=CANONICAL_ASPECT_LABELS[aspect],
            company_name=organized.company_name,
        )
        reasons = reasons_by_aspect.get(aspect.value, [])
        rows.append(
            {
                "review_key": review.review_key,
                "company_name": review.company_name,
                "source": review.source,
                "star_rating": star_rating,
                "aspect": aspect.value,
                "aspect_label": CANONICAL_ASPECT_LABELS[aspect],
                "snippet_preview": snippet[:240],
                "match_reasons": "; ".join(reasons),
                "schema_version": "v3",
                "roberta_sentiment_label": overall.label.value,
                "roberta_sentiment_score": f"{overall.score:.4f}",
                "roberta_signed_score": f"{signed_score(overall):.4f}",
                "gemini_sentiment_label": llm.label.value,
                "gemini_intensity": f"{llm.intensity:.4f}",
                "gemini_confidence": f"{llm.confidence:.4f}",
                "gemini_signed_score": f"{llm.signed_sentiment:.4f}",
                "gemini_reason": llm.reason,
                "gemini_model": llm.model,
                "llm_provider": llm.provider,
                "roberta_gemini_agree": (
                    "yes" if llm.label.value == overall.label.value else "no"
                ),
            }
        )
    return rows


def aggregate_rows(aspect_rows: list[dict]) -> list[dict]:
    buckets: dict[tuple[str, str], list[float]] = defaultdict(list)
    for row in aspect_rows:
        buckets[(row["company_name"], row["aspect"])].append(float(row["gemini_signed_score"]))

    model = active_llm_model() or "gemini"
    aggregate: list[dict] = []
    for insurer in sorted({key[0] for key in buckets}):
        for aspect in ALL_ASPECTS:
            scores = buckets.get((insurer, aspect.value), [])
            if not scores:
                continue
            aggregate.append(
                {
                    "insurer": insurer,
                    "aspect": aspect.value,
                    "aspect_label": CANONICAL_ASPECT_LABELS[aspect],
                    "review_aspect_count": len(scores),
                    "avg_signed_score": f"{sum(scores) / len(scores):.4f}",
                    "backend": "gemini",
                    "schema_version": "v3",
                    "model": model,
                }
            )
    return aggregate


def build_audit_rows(aggregate_rows_data: list[dict], *, sparse_max_n: int = 5) -> list[dict]:
    audit: list[dict] = []
    for row in aggregate_rows_data:
        count = int(row["review_aspect_count"])
        audit.append(
            {
                "insurer": row["insurer"],
                "aspect": row["aspect"],
                "aspect_label": row["aspect_label"],
                "review_score": row["avg_signed_score"],
                "n": count,
                "evidence_status": "SPARSE" if count <= sparse_max_n else "OK",
            }
        )
    audit.sort(key=lambda item: (int(item["n"]), item["insurer"], item["aspect"]))
    return audit


def write_csv(path: Path, fieldnames: list[str], rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def persist_outputs(aspect_rows: list[dict]) -> None:
    aggregate = aggregate_rows(aspect_rows)
    audit = build_audit_rows(aggregate)
    write_csv(V3_CORPUS, CORPUS_FIELDS, aspect_rows)
    write_csv(V3_AGGREGATE, AGGREGATE_FIELDS, aggregate)
    write_csv(processed_path(ROOT, FROZEN_REVIEW_BASELINE), AGGREGATE_FIELDS, aggregate)
    write_csv(processed_path(ROOT, EVIDENCE_AUDIT), AUDIT_FIELDS, audit)


FREEZE_JSON = ROOT / "data" / "processed" / "gemini_corpus_freeze.json"


def load_freeze_keys() -> set[str] | None:
    if not FREEZE_JSON.exists():
        return None
    import json

    payload = json.loads(FREEZE_JSON.read_text(encoding="utf-8"))
    if not payload.get("frozen"):
        return None
    keys = payload.get("review_keys") or []
    return {str(key).strip() for key in keys if str(key).strip()}


def run(
    *,
    full: bool = False,
    dry_run: bool = False,
    delay_sec: float = 0.25,
    company: str | None = None,
    checkpoint_every: int = 25,
    unfreeze: bool = False,
) -> None:
    if unfreeze and FREEZE_JSON.exists():
        FREEZE_JSON.unlink()
        safe_print("Removed corpus freeze.")

    frozen_keys = load_freeze_keys()
    if frozen_keys and not full:
        safe_print(
            f"Corpus frozen at {len(frozen_keys)} review keys ({FREEZE_JSON.name}). "
            "Use --unfreeze to allow delta scoring."
        )
        return

    reviews = load_canonical_reviews()
    if company:
        reviews = [review for review in reviews if review.company_name == company]
        if not reviews:
            safe_print(f"No canonical reviews for company: {company}")
            return

    counts = corpus_source_counts(reviews)
    safe_print("Canonical NLP-ready reviews by source:")
    for source, count in counts.items():
        if count:
            safe_print(f"  {source}: {count}")
    safe_print(f"  TOTAL: {len(reviews)}")
    if company:
        safe_print(f"  Filter: {company}")

    base_corpus = V3_CORPUS
    existing_keys = set() if full else load_existing_keys(base_corpus)
    pending = [review for review in reviews if review.review_key not in existing_keys]
    safe_print(f"\nPending Gemini scoring: {len(pending)} reviews ({'full rebuild' if full else 'delta'})")
    safe_print(f"  Base corpus: {base_corpus.name}")

    if dry_run:
        return

    kept_rows = [] if full else load_existing_rows(base_corpus)
    if full:
        kept_rows = []

    merged_aspect_rows = list(kept_rows)
    new_aspect_rows: list[dict] = []
    scored_keys: set[str] = set(existing_keys)

    for index, review in enumerate(pending, start=1):
        safe_print(f"[{index}/{len(pending)}] {review.company_name} ({review.source})")
        try:
            rows = build_aspect_rows(review)
            new_aspect_rows.extend(rows)
            merged_aspect_rows.extend(rows)
            scored_keys.add(review.review_key)
        except Exception as exc:
            safe_print(f"  FAILED: {exc}")

        if checkpoint_every > 0 and index % checkpoint_every == 0:
            persist_outputs(merged_aspect_rows)
            safe_print(f"  checkpoint saved ({len(scored_keys)} review keys in corpus)")

        time.sleep(delay_sec)

    safe_print(f"\nAspect rows: {len(kept_rows)} kept + {len(new_aspect_rows)} new = {len(merged_aspect_rows)}")
    persist_outputs(merged_aspect_rows)

    safe_print(f"\nWrote {V3_CORPUS}")
    safe_print(f"Wrote {V3_AGGREGATE}")
    safe_print(f"Updated {processed_path(ROOT, FROZEN_REVIEW_BASELINE)}")
    safe_print(f"Updated {processed_path(ROOT, EVIDENCE_AUDIT)}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Rebuild Gemini v3 review corpus and frozen baseline.")
    parser.add_argument("--full", action="store_true", help="Rescore all reviews (not just delta).")
    parser.add_argument("--dry-run", action="store_true", help="Print counts only.")
    parser.add_argument("--delay", type=float, default=0.25, help="Seconds between Gemini calls.")
    parser.add_argument("--company", type=str, help="Score one insurer only.")
    parser.add_argument(
        "--checkpoint-every",
        type=int,
        default=25,
        help="Save v3 CSVs every N reviews (0=only at end).",
    )
    parser.add_argument(
        "--unfreeze",
        action="store_true",
        help="Remove corpus freeze and allow delta scoring.",
    )
    args = parser.parse_args()
    run(
        full=args.full,
        dry_run=args.dry_run,
        delay_sec=args.delay,
        company=args.company,
        checkpoint_every=args.checkpoint_every,
        unfreeze=args.unfreeze,
    )


if __name__ == "__main__":
    main()
