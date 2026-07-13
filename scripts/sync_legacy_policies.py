"""Copy policies_expanded.csv → policies.csv when legacy file is not locked."""

from __future__ import annotations

import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXPANDED = ROOT / "data" / "policies" / "policies_expanded.csv"
LEGACY = ROOT / "data" / "policies" / "policies.csv"


def main() -> int:
    if not EXPANDED.exists():
        print(f"FAIL: missing {EXPANDED}")
        return 1
    try:
        shutil.copy2(EXPANDED, LEGACY)
    except OSError as exc:
        print(f"FAIL: could not write {LEGACY}: {exc}")
        print("Close policies.csv in Excel/IDE and rerun.")
        return 1
    print(f"OK: synced {LEGACY.name} from {EXPANDED.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
