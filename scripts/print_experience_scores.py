"""Print overall insurer experience scores (balanced weights, sparse-aware)."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.services.hybrid_recommender import default_experience_weights, experience_score_for_insurer
from app.services.insurer_recommender import load_insurer_aspect_matrix
from app.services.recommendation_presenter import sentiment_label

TARGETS = ("Star Health", "ICICI Lombard Health", "HDFC ERGO Health")


def main() -> None:
    matrix = load_insurer_aspect_matrix()
    weights = default_experience_weights()
    print("Overall experience (balanced, n>5 aspects):")
    rows = []
    for insurer in TARGETS:
        score, _, usable = experience_score_for_insurer(insurer, weights, matrix)
        rows.append((score, insurer, sentiment_label(score) if score is not None else "N/A", usable))
    for score, insurer, label, usable in sorted(rows, key=lambda item: item[0] or -2, reverse=True):
        print(f"  {insurer:<26} {score:+.4f}  {label:<10}  tiebreak={usable}")


if __name__ == "__main__":
    main()
