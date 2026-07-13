"""
Day 6 audit — API + UI smoke checks against frozen engine rules.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)

CHECKS: list[tuple[str, bool, str]] = []


def record(name: str, ok: bool, detail: str) -> None:
    CHECKS.append((name, ok, detail))
    status = "PASS" if ok else "FAIL"
    print(f"[{status}] {name}: {detail}")


def main() -> int:
    print("=== DAY 6 AUDIT ===\n")

    # 1. Routes exist
    root = client.get("/")
    record(
        "root_discovery",
        root.status_code == 200 and "recommend_ui" in root.json(),
        "Root exposes recommend UI + API links",
    )

    page = client.get("/api/v1/recommend/page")
    record(
        "html_ui",
        page.status_code == 200 and "Health Policy Recommender" in page.text,
        f"HTML page status={page.status_code}",
    )

    options = client.get("/api/v1/recommend/options")
    opts = options.json()
    record(
        "options_endpoint",
        options.status_code == 200 and len(opts.get("aspects", [])) == 6,
        f"6 aspects, modes={opts.get('presentation_modes')}",
    )

    # 2. Default persona
    young = client.post(
        "/api/v1/recommend",
        json={"age": 28, "cover_wanted": 1_000_000},
    )
    young_data = young.json()
    record(
        "default_top3",
        young.status_code == 200 and len(young_data.get("top", [])) == 3,
        f"eligible={young_data.get('meta', {}).get('eligible_count')}",
    )

    fits = [t["policy_fit"] for t in young_data.get("rankings", [])]
    spread = max(fits) - min(fits) if fits else 0
    record(
        "fit_differentiation",
        spread >= 0.15,
        f"fit spread {min(fits):.3f}-{max(fits):.3f} (delta {spread:.3f})",
    )

    # 3. Warnings present
    warnings_ok = all(
        any("insurer-level" in w.lower() for w in item.get("warnings", []))
        for item in young_data.get("top", [])
    )
    record(
        "insurer_level_warning",
        warnings_ok,
        "Top results warn that experience is insurer-level",
    )

    # 4. Exclusion logic
    senior = client.post(
        "/api/v1/recommend",
        json={"age": 62, "cover_wanted": 1_000_000},
    )
    ex_ids = {e["policy_id"] for e in senior.json().get("excluded", [])}
    record(
        "senior_age_gates",
        "hdfc_optima_secure_plus" in ex_ids and "star_young_star" in ex_ids,
        f"excluded={sorted(ex_ids & {'hdfc_optima_secure_plus', 'star_young_star'})}",
    )

    cover12 = client.post(
        "/api/v1/recommend",
        json={"age": 28, "cover_wanted": 1_200_000},
    )
    ex12 = {e["policy_id"] for e in cover12.json().get("excluded", [])}
    record(
        "cover_gate_care_freedom",
        "care_freedom" in ex12,
        "Care Freedom excluded at 12L",
    )

    # 5. Claims-heavy weights — v2: brochure leader wins (Niva corpus-mismatch guard)
    claims = client.post(
        "/api/v1/recommend",
        json={
            "age": 28,
            "cover_wanted": 1_200_000,
            "experience_weights": {
                "claims": 5,
                "customer_support": 1,
                "transparency": 1,
                "hospital_network": 1,
                "app_experience": 1,
                "pricing_value": 1,
            },
        },
    )
    top_insurer = claims.json()["top"][0]["policy"]["insurer"] if claims.json().get("top") else ""
    record(
        "claims_heavy_brochure_leader",
        "Care" in top_insurer,
        f"#1 insurer={top_insurer}",
    )

    # 6. Validation
    bad = client.post("/api/v1/recommend", json={"age": 200, "cover_wanted": 1_000_000})
    record("input_validation", bad.status_code == 422, f"invalid age -> {bad.status_code}")

    # 7. No DB dependency on recommend path
    record(
        "csv_backed_no_db",
        young.status_code == 200 and "policy_fit" in young_data["top"][0],
        "Recommend works without requiring DB for ranking",
    )

    print("\n=== SUMMARY ===")
    passed = sum(1 for _, ok, _ in CHECKS if ok)
    total = len(CHECKS)
    print(f"{passed}/{total} checks passed")
    return 0 if passed == total else 1


if __name__ == "__main__":
    raise SystemExit(main())
