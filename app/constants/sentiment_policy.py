"""
Sentiment backend policy for insuranceREC.

Frozen MVP: v3_rescored outputs are used at runtime (875 review×aspect rows).
Historical v1/baseline/RoBERTa filenames were removed during repo cleanup.
"""

from __future__ import annotations

from pathlib import Path

PRIMARY_SENTIMENT_BACKEND = "gemini"
BASELINE_SENTIMENT_BACKEND = "roberta"

PRIMARY_CLAIM = (
    "Gemini selected as the sentiment layer based on a clean v3 snippet "
    "disagreement audit (more context-sensitive / decisive than RoBERTa). "
    "Human-ground-truth accuracy is not established."
)

# Frozen canonical outputs (do not rerun Gemini for ranking consistency)
PRIMARY_ASPECT_SENTIMENTS = "gemini_review_aspect_sentiments_v3_rescored.csv"
PRIMARY_INSURER_AGGREGATE = "gemini_insurer_aspect_sentiment_v3_rescored.csv"
FROZEN_REVIEW_BASELINE = "review_baseline_frozen.csv"
EVIDENCE_AUDIT = "insurer_aspect_evidence_audit.csv"


def processed_path(root: Path, filename: str) -> Path:
    return root / "data" / "processed" / filename
