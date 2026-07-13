"""
Aspect sentiment for reviews using keyword-focused snippets.

Default backend comes from settings.sentiment_backend:
  - gemini  → PRIMARY (see app.constants.sentiment_policy)
  - roberta → BASELINE only

RoBERTa is demoted, not discarded. Prefer Gemini outputs for ranking once
gemini_review_aspect_sentiments.csv is complete. Keep RoBERTa CSVs for comparison.
"""

from __future__ import annotations

from dataclasses import dataclass

from app.constants.canonical_aspects import CANONICAL_ASPECT_LABELS, CanonicalAspect
from app.constants.sentiment_policy import BASELINE_SENTIMENT_BACKEND, PRIMARY_SENTIMENT_BACKEND
from app.core.config import settings
from app.services.aspect_organizer import aspect_match_reasons, organize_review
from app.services.aspect_snippet import extract_aspect_snippet
from app.services.llm_sentiment import analyze_aspect_snippet
from app.services.roberta_sentiment import RobertaResult, analyze_text, signed_score


@dataclass(frozen=True)
class AspectSentimentResult:
    aspect: CanonicalAspect
    aspect_label: str
    snippet: str
    sentiment_label: str
    sentiment_score: float
    raw_label: str
    match_reasons: str
    backend: str = PRIMARY_SENTIMENT_BACKEND


@dataclass(frozen=True)
class ReviewSentimentResult:
    review_key: str
    company_name: str
    source: str
    star_rating: int
    title: str
    content: str
    overall: RobertaResult
    overall_signed_score: float
    aspects: tuple[AspectSentimentResult, ...]
    backend: str = PRIMARY_SENTIMENT_BACKEND


def _review_text(row: dict) -> str:
    title = (row.get("title") or "").strip()
    content = (row.get("content") or row.get("cleaned_content") or "").strip()
    return f"{title} {content}".strip()


def resolve_sentiment_backend(backend: str | None = None) -> str:
    chosen = (backend or settings.sentiment_backend or PRIMARY_SENTIMENT_BACKEND).strip().lower()
    if chosen not in {PRIMARY_SENTIMENT_BACKEND, BASELINE_SENTIMENT_BACKEND}:
        raise ValueError(
            f"Unknown sentiment_backend '{chosen}'. "
            f"Use '{PRIMARY_SENTIMENT_BACKEND}' (primary) or "
            f"'{BASELINE_SENTIMENT_BACKEND}' (baseline)."
        )
    return chosen


def analyze_review_row(
    row: dict,
    *,
    source: str,
    review_key: str,
    backend: str | None = None,
) -> ReviewSentimentResult:
    """
    Tag aspects from text, extract snippets, score sentiment.

    backend=None → settings.sentiment_backend (default: gemini / primary)
    backend='roberta' → explicit baseline path (used by run_roberta_corpus.py)
    """
    engine = resolve_sentiment_backend(backend)
    organized = organize_review(row, source=source)
    text = _review_text(row)
    reasons_by_aspect = aspect_match_reasons(row, source=source)

    # Overall review score: RoBERTa baseline for local offline signal;
    # Gemini path still uses RoBERTa overall until a dedicated Gemini overall exists.
    overall = analyze_text(text)

    aspect_results: list[AspectSentimentResult] = []
    for aspect in organized.aspects:
        snippet = extract_aspect_snippet(text, aspect, company_name=organized.company_name)
        reasons = reasons_by_aspect.get(aspect.value, [])

        if engine == PRIMARY_SENTIMENT_BACKEND:
            llm = analyze_aspect_snippet(
                snippet=snippet,
                aspect_label=CANONICAL_ASPECT_LABELS[aspect],
                company_name=organized.company_name,
            )
            aspect_results.append(
                AspectSentimentResult(
                    aspect=aspect,
                    aspect_label=CANONICAL_ASPECT_LABELS[aspect],
                    snippet=snippet,
                    sentiment_label=llm.label.value,
                    sentiment_score=llm.score,
                    raw_label=llm.raw_label,
                    match_reasons="; ".join(reasons),
                    backend=engine,
                )
            )
        else:
            result = analyze_text(snippet)
            aspect_results.append(
                AspectSentimentResult(
                    aspect=aspect,
                    aspect_label=CANONICAL_ASPECT_LABELS[aspect],
                    snippet=snippet,
                    sentiment_label=result.label.value,
                    sentiment_score=result.score,
                    raw_label=result.raw_label,
                    match_reasons="; ".join(reasons),
                    backend=engine,
                )
            )

    rating_raw = (
        row.get("rating")
        or row.get("refined_rating")
        or row.get("listing_rating")
        or 3
    )

    return ReviewSentimentResult(
        review_key=review_key,
        company_name=organized.company_name,
        source=source,
        star_rating=int(float(rating_raw)),
        title=organized.title,
        content=text,
        overall=overall,
        overall_signed_score=signed_score(overall),
        aspects=tuple(aspect_results),
        backend=engine,
    )


def analyze_review_row_baseline(row: dict, *, source: str, review_key: str) -> ReviewSentimentResult:
    """Explicit RoBERTa baseline path — do not use for primary ranking."""
    return analyze_review_row(
        row,
        source=source,
        review_key=review_key,
        backend=BASELINE_SENTIMENT_BACKEND,
    )
