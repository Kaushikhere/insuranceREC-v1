"""
Deduplicate a collected reviews CSV in place (creates .bak backup).

Run:
    python scripts/dedupe_csv_reviews.py data/raw/playstore_health_reviews.csv
"""

from __future__ import annotations

import argparse
import csv
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.services.review_dedupe import content_dedupe_key

csv.field_size_limit(sys.maxsize)


def dedupe_csv(csv_path: Path) -> tuple[int, int]:
    rows = list(csv.DictReader(csv_path.open(encoding="utf-8")))
    if not rows:
        return 0, 0

    fieldnames = list(rows[0].keys())
    seen: set[tuple[str, str, str]] = set()
    seen_urls: set[str] = set()
    unique: list[dict] = []

    for row in rows:
        company = (row.get("company_name") or "").strip()
        source = (row.get("source") or "play_store").strip()
        content = (row.get("content") or "").strip()
        url = (row.get("review_url") or row.get("review_id") or "").strip().lower()

        if url:
            if url in seen_urls:
                continue
            seen_urls.add(url)

        key = content_dedupe_key(source=source, company_name=company, content=content)
        if key in seen:
            continue
        seen.add(key)
        unique.append(row)

    backup = csv_path.with_suffix(csv_path.suffix + ".bak")
    shutil.copy2(csv_path, backup)

    with csv_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(unique)

    return len(rows), len(unique)


def main() -> None:
    parser = argparse.ArgumentParser(description="Deduplicate a reviews CSV file")
    parser.add_argument("csv_path", type=Path)
    args = parser.parse_args()

    before, after = dedupe_csv(args.csv_path)
    print(f"{args.csv_path}: {before} -> {after} rows ({before - after} removed)")


if __name__ == "__main__":
    main()
