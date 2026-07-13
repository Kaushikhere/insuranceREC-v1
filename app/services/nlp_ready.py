"""Shared NLP-ready assessment used by CSV pipelines and PostgreSQL sync."""

from __future__ import annotations

from app.services.review_refinement import refine_review


def assess_nlp_ready(
    *,
    content: str,
    company_name: str = "",
    rating: int = 3,
    nlp_ready_flag: str | bool | None = None,
) -> bool:
    """Return True when a review belongs in the canonical NLP corpus."""
    if isinstance(nlp_ready_flag, bool):
        return nlp_ready_flag
    if str(nlp_ready_flag or "").lower() == "true":
        return True

    text = (content or "").strip()
    if not text:
        return False

    refined = refine_review(
        review_id="assess",
        company_name=company_name,
        rating=max(1, min(5, int(rating))),
        content=text,
    )
    return refined.nlp_ready


def parse_rating(row: dict, *, rating_key: str = "rating") -> int:
    rating_raw = (
        row.get(rating_key)
        or row.get("refined_rating")
        or row.get("listing_rating")
        or row.get("rating")
        or 3
    )
    return max(1, min(5, int(float(rating_raw))))


def is_nlp_ready_row(row: dict, *, rating_key: str = "rating") -> bool:
    content = (row.get("content") or row.get("cleaned_content") or "").strip()
    return assess_nlp_ready(
        content=content,
        company_name=row.get("company_name", ""),
        rating=parse_rating(row, rating_key=rating_key),
        nlp_ready_flag=row.get("nlp_ready"),
    )
