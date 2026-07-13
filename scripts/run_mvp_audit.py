"""Unified MVP audit — policy data, API, tests (no pipeline reruns)."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PYTHON = ROOT / "venv" / "Scripts" / "python.exe"
if not PYTHON.exists():
    PYTHON = Path(sys.executable)


def run(label: str, args: list[str]) -> bool:
    print(f"\n=== {label} ===")
    result = subprocess.run(
        [str(PYTHON), *args],
        cwd=ROOT,
        capture_output=False,
    )
    ok = result.returncode == 0
    print(f"[{'PASS' if ok else 'FAIL'}] {label}")
    return ok


def main() -> int:
    checks = [
        ("Policy CSV validation", ["scripts/validate_policies_csv.py"]),
        ("Day 6 API audit", ["scripts/audit_day6.py"]),
        ("Test suite", ["-m", "pytest", "tests/", "-q", "--tb=no"]),
    ]
    results = [run(label, args) for label, args in checks]

    legacy = ROOT / "data" / "policies" / "policies.csv"
    expanded = ROOT / "data" / "policies" / "policies_expanded.csv"
    if legacy.exists() and expanded.exists():
        legacy_lines = len(legacy.read_text(encoding="utf-8").splitlines())
        expanded_lines = len(expanded.read_text(encoding="utf-8").splitlines())
        synced = legacy_lines == expanded_lines
        print(f"\n=== Legacy policies.csv sync ===")
        print(
            f"[{'PASS' if synced else 'WARN'}] policies.csv lines={legacy_lines}, "
            f"expanded={expanded_lines}"
        )
        if not synced:
            print("  Run: python scripts/sync_legacy_policies.py (close file lock first)")

    print("\n=== External validation baseline (informational) ===")
    subprocess.run(
        [str(PYTHON), "scripts/export_validation_baseline.py", "--json-only"],
        cwd=ROOT,
        capture_output=False,
    )
    print("[INFO] Validation prompts: docs/EXTERNAL_SENTIMENT_VALIDATION.md")

    print("\n=== MVP AUDIT SUMMARY ===")
    passed = sum(results)
    print(f"{passed}/{len(results)} core checks passed")
    return 0 if all(results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
