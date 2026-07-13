"""Export frozen engine labels and ranking baseline for external validation."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import pandas as pd

from app.constants.canonical_aspects import CANONICAL_ASPECT_LABELS, CanonicalAspect
from app.services.hybrid_recommender import recommend_policies
from app.services.recommendation_presenter import sentiment_label

BASELINE_CSV = ROOT / "data" / "processed" / "review_baseline_frozen.csv"
CORPUS_CSV = ROOT / "data" / "processed" / "gemini_review_aspect_sentiments_v3_rescored.csv"
SNAPSHOT_JSON = ROOT / "data" / "validation" / "engine_baseline_snapshot.json"
SPARSE_MAX_N = 5

INSURER_ORDER = [
    "Care Health Insurance",
    "Niva Bupa Health",
    "Star Health",
    "HDFC ERGO Health",
    "ICICI Lombard Health",
]

ASPECT_ORDER = [a.value for a in CanonicalAspect]


def _load_baseline() -> pd.DataFrame:
    df = pd.read_csv(BASELINE_CSV)
    df["sentiment_label"] = df["avg_signed_score"].apply(sentiment_label)
    df["sparse"] = df["review_aspect_count"] <= SPARSE_MAX_N
    return df


def _build_matrix(df: pd.DataFrame) -> list[dict]:
    rows: list[dict] = []
    for insurer in INSURER_ORDER:
        for aspect in ASPECT_ORDER:
            cell = df[(df["insurer"] == insurer) & (df["aspect"] == aspect)]
            if cell.empty:
                continue
            row = cell.iloc[0]
            rows.append(
                {
                    "insurer": insurer,
                    "aspect": aspect,
                    "aspect_label": row["aspect_label"],
                    "evidence_count": int(row["review_aspect_count"]),
                    "avg_signed_score": round(float(row["avg_signed_score"]), 4),
                    "sentiment_label": row["sentiment_label"],
                    "sparse": bool(row["sparse"]),
                }
            )
    return rows


def _care_topic_frequency() -> list[dict]:
    corpus = pd.read_csv(CORPUS_CSV)
    care = corpus[corpus["company_name"].str.contains("Care", case=False, na=False)]
    counts = care["aspect"].value_counts()
    return [
        {"aspect": aspect, "snippet_count": int(counts.get(aspect, 0))}
        for aspect in sorted(counts.index, key=lambda a: counts[a], reverse=True)
    ]


def _level4_ranking() -> list[dict]:
    result = recommend_policies(age=28, cover_wanted=1_000_000)
    return [
        {
            "rank": item.rank,
            "policy_name": item.policy.policy_name,
            "insurer": item.policy.insurer,
            "policy_fit": round(item.policy_fit, 3),
            "experience_score": round(item.experience_score, 4)
            if item.experience_score is not None
            else None,
            "tie_break_applied": item.tie_break_applied,
        }
        for item in result.top
    ]


def _blind_comparison_block(matrix: list[dict]) -> dict[str, dict[str, str]]:
    """Labels only — for pasting after independent public research."""
    block: dict[str, dict[str, str]] = {}
    for row in matrix:
        insurer = row["insurer"]
        if insurer not in block:
            block[insurer] = {}
        block[insurer][row["aspect_label"]] = row["sentiment_label"]
    return block


def build_snapshot() -> dict:
    df = _load_baseline()
    matrix = _build_matrix(df)
    return {
        "schema_version": "validation_baseline_v2",
        "engine_version": "v2-engine",
        "fit_tie_band": 0.01,
        "ranking_mode": "hierarchical_premium_then_experience_exact_ties",
        "source_csv": str(BASELINE_CSV.relative_to(ROOT)),
        "label_thresholds": {
            "positive_min": 0.15,
            "negative_max": -0.15,
        },
        "sparse_max_n": SPARSE_MAX_N,
        "matrix": matrix,
        "care_topic_frequency": _care_topic_frequency(),
        "level4_scenario": {
            "age": 28,
            "cover_wanted": 1_000_000,
            "experience_weights": "balanced (all 1.0)",
            "top_policies": _level4_ranking(),
        },
        "level10_blind_comparison": _blind_comparison_block(matrix),
    }


def _print_matrix(matrix: list[dict]) -> None:
    print("\n=== Engine sentiment matrix (5 insurers x 6 aspects) ===\n")
    for insurer in INSURER_ORDER:
        print(f"{insurer}")
        for row in matrix:
            if row["insurer"] != insurer:
                continue
            sparse_tag = " [SPARSE]" if row["sparse"] else ""
            print(
                f"  {row['aspect_label']:20s}  {row['sentiment_label']:8s}  "
                f"n={row['evidence_count']:3d}  score={row['avg_signed_score']:+.4f}{sparse_tag}"
            )
        print()


def _print_care_frequency(freq: list[dict]) -> None:
    print("=== Care topic frequency (Level 3 reference) ===\n")
    for item in freq:
        label = CANONICAL_ASPECT_LABELS.get(
            CanonicalAspect(item["aspect"]), item["aspect"]
        )
        print(f"  {label:20s}  {item['snippet_count']:3d} snippets")
    print()


def _print_level4(scenario: dict) -> None:
    print("=== Level 4 ranking baseline (age 28, Rs.10L, balanced weights) ===\n")
    for item in scenario["top_policies"]:
        print(
            f"  #{item['rank']} {item['policy_name']} ({item['insurer']})  "
            f"policy_fit={item['policy_fit']:.3f}"
        )
    print()


def _print_blind_comparison(block: dict[str, dict[str, str]]) -> None:
    print("=== Level 10 blind comparison block (labels only) ===\n")
    print(json.dumps(block, indent=2))
    print()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--write-json",
        action="store_true",
        help=f"Write snapshot to {SNAPSHOT_JSON.relative_to(ROOT)}",
    )
    parser.add_argument("--json-only", action="store_true", help="Only write JSON, no stdout")
    args = parser.parse_args()

    snapshot = build_snapshot()

    if args.write_json or args.json_only:
        SNAPSHOT_JSON.parent.mkdir(parents=True, exist_ok=True)
        SNAPSHOT_JSON.write_text(json.dumps(snapshot, indent=2), encoding="utf-8")
        if not args.json_only:
            print(f"Wrote {SNAPSHOT_JSON.relative_to(ROOT)}")

    if not args.json_only:
        _print_matrix(snapshot["matrix"])
        _print_care_frequency(snapshot["care_topic_frequency"])
        _print_level4(snapshot["level4_scenario"])
        _print_blind_comparison(snapshot["level10_blind_comparison"])

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
