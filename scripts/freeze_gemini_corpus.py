#!/usr/bin/env python3
"""
Pin the Gemini v3 corpus to a fixed set of scored review keys.

Use when a partial corpus produces stable experience scores and you do not
want delta scoring to pull in noisier batches.

Run:
    python scripts/freeze_gemini_corpus.py --keys 534
    python scripts/freeze_gemini_corpus.py --unfreeze
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import OrderedDict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.run_gemini_corpus import (
    CORPUS_FIELDS,
    V3_CORPUS,
    load_existing_rows,
    persist_outputs,
    safe_print,
)

FREEZE_JSON = ROOT / "data" / "processed" / "gemini_corpus_freeze.json"


def ordered_review_keys(rows: list[dict]) -> list[str]:
    seen: OrderedDict[str, None] = OrderedDict()
    for row in rows:
        key = (row.get("review_key") or "").strip()
        if key:
            seen.setdefault(key, None)
    return list(seen.keys())


def freeze(*, max_keys: int) -> None:
    rows = load_existing_rows(V3_CORPUS)
    if not rows:
        safe_print(f"No rows in {V3_CORPUS}")
        sys.exit(1)

    by_key: OrderedDict[str, list[dict]] = OrderedDict()
    for row in rows:
        key = (row.get("review_key") or "").strip()
        if key:
            by_key.setdefault(key, []).append(row)

    keys = list(by_key.keys())
    if max_keys > len(keys):
        safe_print(f"Only {len(keys)} review keys in corpus; cannot freeze at {max_keys}.")
        sys.exit(1)

    keep_keys = keys[:max_keys]
    trimmed = [row for key in keep_keys for row in by_key[key]]
    persist_outputs(trimmed, promote=True)

    FREEZE_JSON.write_text(
        json.dumps(
            {
                "frozen": True,
                "max_review_keys": max_keys,
                "review_keys": keep_keys,
                "aspect_rows": len(trimmed),
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    safe_print(f"Frozen Gemini corpus at {max_keys} review keys ({len(trimmed)} aspect rows).")
    safe_print(f"Wrote {FREEZE_JSON}")


def unfreeze() -> None:
    if FREEZE_JSON.exists():
        FREEZE_JSON.unlink()
    safe_print("Gemini corpus freeze removed. Delta scoring allowed again.")


def main() -> None:
    parser = argparse.ArgumentParser(description="Freeze Gemini v3 corpus to N review keys.")
    parser.add_argument("--keys", type=int, default=534, help="Keep first N review keys (file order).")
    parser.add_argument("--unfreeze", action="store_true", help="Remove freeze lock only.")
    args = parser.parse_args()

    if args.unfreeze:
        unfreeze()
        return
    freeze(max_keys=args.keys)


if __name__ == "__main__":
    main()
