"""Shared helpers for review content deduplication."""

from __future__ import annotations


def normalize_review_content(content: str) -> str:
    return " ".join((content or "").strip().lower().split())


def content_dedupe_key(*, source: str, company_name: str, content: str) -> tuple[str, str, str]:
    return (source, company_name, normalize_review_content(content))
