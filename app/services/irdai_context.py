"""
IRDAI public benchmark facts — context only, never ranking input.
"""

from __future__ import annotations

import csv
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
IRDAI_CSV = PROJECT_ROOT / "data" / "reference" / "irdai_public_benchmarks_fy2023_24.csv"

METRIC_LABELS: dict[str, str] = {
    "claims_paid_within_3_months_pct": "Claims paid within 3 months",
}

REGULATOR_DISCLAIMER = (
    "Public IRDAI handbook statistics (FY 2023–24). Shown for context only — "
    "not used in ranking. Review sentiment and claim settlement timelines measure "
    "different things. General insurers' figures may include non-health business."
)


@dataclass(frozen=True)
class RegulatorFact:
    project_insurer: str
    irdai_legal_name: str
    insurer_sector: str
    fiscal_year: str
    metric: str
    metric_label: str
    value: float
    unit: str
    verification_status: str
    source_title: str
    source_url: str

    def display_value(self) -> str:
        if self.unit == "percent":
            return f"{self.value:.2f}%"
        return f"{self.value} {self.unit}"

    def to_dict(self) -> dict:
        return {
            "project_insurer": self.project_insurer,
            "irdai_legal_name": self.irdai_legal_name,
            "insurer_sector": self.insurer_sector,
            "fiscal_year": self.fiscal_year,
            "metric": self.metric,
            "metric_label": self.metric_label,
            "value": self.value,
            "unit": self.unit,
            "display_value": self.display_value(),
            "verification_status": self.verification_status,
            "source_title": self.source_title,
            "source_url": self.source_url,
        }


@lru_cache(maxsize=1)
def load_regulator_facts(csv_path: Path | None = None) -> tuple[RegulatorFact, ...]:
    path = csv_path or IRDAI_CSV
    facts: list[RegulatorFact] = []
    with path.open(encoding="utf-8", newline="") as fh:
        for row in csv.DictReader(fh):
            facts.append(
                RegulatorFact(
                    project_insurer=row["project_insurer"].strip(),
                    irdai_legal_name=row["irdai_legal_name"].strip(),
                    insurer_sector=row["insurer_sector"].strip(),
                    fiscal_year=row["fiscal_year"].strip(),
                    metric=row["metric"].strip(),
                    metric_label=METRIC_LABELS.get(
                        row["metric"].strip(),
                        row["metric"].strip().replace("_", " ").title(),
                    ),
                    value=float(row["value"]),
                    unit=row["unit"].strip(),
                    verification_status=row["verification_status"].strip(),
                    source_title=row["source_title"].strip(),
                    source_url=row["source_url"].strip(),
                )
            )
    return tuple(facts)


def facts_by_insurer(
    csv_path: Path | None = None,
) -> dict[str, tuple[RegulatorFact, ...]]:
    grouped: dict[str, list[RegulatorFact]] = {}
    for fact in load_regulator_facts(csv_path):
        grouped.setdefault(fact.project_insurer, []).append(fact)
    return {k: tuple(v) for k, v in grouped.items()}


def facts_for_insurers(
    insurers: set[str] | frozenset[str],
    *,
    csv_path: Path | None = None,
) -> list[dict]:
    by_insurer = facts_by_insurer(csv_path)
    out: list[dict] = []
    for insurer in sorted(insurers):
        for fact in by_insurer.get(insurer, ()):
            out.append(fact.to_dict())
    return out
