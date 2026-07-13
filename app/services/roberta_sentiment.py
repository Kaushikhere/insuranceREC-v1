"""
Pretrained RoBERTa sentiment via Hugging Face transformers.

STATUS: BASELINE ONLY (demoted).
Primary sentiment layer is Gemini — see app.constants.sentiment_policy.
Keep this module and existing RoBERTa CSVs for A-B comparison / offline runs.
Do not use as the default ranking signal going forward.
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache

from app.models.enums import SentimentLabel

MODEL_NAME = "cardiffnlp/twitter-roberta-base-sentiment-latest"
MAX_CHARS = 4000


@dataclass(frozen=True)
class RobertaResult:
    label: SentimentLabel
    score: float
    raw_label: str


def _map_label(raw: str) -> SentimentLabel:
    normalized = raw.lower().replace("label_", "")
    if "neg" in normalized:
        return SentimentLabel.NEGATIVE
    if "pos" in normalized:
        return SentimentLabel.POSITIVE
    return SentimentLabel.NEUTRAL


@lru_cache(maxsize=1)
def _pipeline():
    from transformers import pipeline

    return pipeline(
        "sentiment-analysis",
        model=MODEL_NAME,
        truncation=True,
        max_length=512,
    )


def signed_score(result: RobertaResult) -> float:
    """Map label + confidence to a signed score in [-1, 1]."""
    if result.label == SentimentLabel.POSITIVE:
        return result.score
    if result.label == SentimentLabel.NEGATIVE:
        return -result.score
    return 0.0


def analyze_text(text: str) -> RobertaResult:
    content = (text or "").strip()
    if not content:
        return RobertaResult(
            label=SentimentLabel.NEUTRAL,
            score=0.0,
            raw_label="empty",
        )

    if len(content) > MAX_CHARS:
        content = content[:MAX_CHARS]

    outputs = _pipeline()(content)[0]
    raw_label = str(outputs["label"])
    return RobertaResult(
        label=_map_label(raw_label),
        score=float(outputs["score"]),
        raw_label=raw_label,
    )
