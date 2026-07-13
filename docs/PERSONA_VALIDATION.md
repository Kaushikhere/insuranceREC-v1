# Persona Validation Matrix

**Generated:** 2026-07-12  
**Source:** Existing evaluation scripts — no pipeline rerun.  
**Scripts:** `scripts/audit_day6.py`, `scripts/run_mvp_audit.py`, `tests/test_recommend_api.py`

---

## Purpose

Confirm the hybrid engine behaves as designed across representative user profiles.  
This is **behavioural validation**, not accuracy vs ground truth (we have no human-labelled policy preference labels).

> **Not the same as external sentiment validation.** Personas test that exclusions, tie-breaks, and ranking order work correctly. To verify that aspect sentiment labels match real-world public opinion, use [`EXTERNAL_SENTIMENT_VALIDATION.md`](EXTERNAL_SENTIMENT_VALIDATION.md) and record findings in [`validation/EXTERNAL_VALIDATION_RESULTS.md`](validation/EXTERNAL_VALIDATION_RESULTS.md).

---

## Persona matrix

| Persona | Age | Cover | Experience weights | Eligible | Excluded (key) | Expected Top 3 | Validated |
|---------|-----|-------|------------------|----------|----------------|----------------|-----------|
| **young_10l** | 28 | 10L | balanced (all 1) | 15 | — | Care Supreme, Care Advantage, Niva Platinum+ | ✅ |
| **young_12l** | 28 | 12L | balanced | 14 | care_freedom | Care Supreme, Care Advantage, Niva Platinum+ | ✅ |
| **mid_15l** | 35 | 15L | balanced | 14 | care_freedom | Care Supreme, Care Advantage, Niva Platinum+ | ✅ |
| **senior_62** | 62 | 10L | balanced | 13 | hdfc_optima_secure_plus, star_young_star | Care Supreme, Care Advantage, Niva Platinum+ | ✅ |
| **age_38** | 38 | 10L | balanced | 15 | — | Care Supreme, Care Advantage, Niva Platinum+ | ✅ |
| **high_cover_1cr** | 40 | 1Cr | balanced | 14 | care_freedom | Care Supreme, Care Advantage, Niva Platinum+ | ✅ |
| **claims_heavy** | 28 | 12L | claims=5, others=1 | 14 | care_freedom | **Niva Platinum+, Titanium+, Aspire** | ✅ |

---

## What each persona tests

### young_10l — baseline
- All 15 policies eligible
- Fit spread **0.770 – 0.950** (delta 0.180) — proves 15-policy catalog differentiates
- Flagship policies lead on brochure fit

### young_12l — cover gate
- **Care Freedom** excluded (`insufficient_cover` — max SI 10L)
- Confirms eligibility runs before ranking

### senior_62 — age gates
- **HDFC Optima Secure+** excluded (`age_out_of_range` — max entry 60)
- **Young Star** excluded (`age_out_of_range` — max entry 40)
- 13 policies remain eligible

### claims_heavy — v2 hierarchical rank (no Niva flip)

- Claims-heavy weights no longer push Niva to #1 (corpus-mismatch guard on Niva claims/support)
- **Care Supreme** stays #1 on brochure fit + premium within band
- Proves reviews are a last-resort tie-break, not the primary signal

---

## Within-insurer differentiation (Care, age 28, 10L)

| Rank | Policy | Fit | Differentiator |
|------|--------|-----|----------------|
| #1 | Care Supreme | 0.950 | 0% co-pay, actuals room, unlimited restore |
| #2 | Care Advantage | 0.910 | Same insurer experience; slightly weaker restore tier |
| #14 | Care Freedom | 0.860 | 20% co-pay, shared room, PED 2y, max 10L |

Same insurer experience score (0.161) — fit score separates plans.

---

## Fit spread vs 5-policy catalog

| Catalog | Eligible (28, 10L) | Fit spread |
|---------|-------------------|------------|
| 5 policies (legacy) | 5 | **0.000** (all 0.950) |
| 15 policies (active) | 15 | **0.180** (0.770–0.950) |

Validated via `scripts/audit_day6.py` (fit spread check) and integration tests.

---

## Day 6 API audit (11/11 passed)

| Check | Result |
|-------|--------|
| UI page loads | PASS |
| Options endpoint (6 aspects) | PASS |
| Default top 3 | PASS |
| Fit differentiation | PASS |
| Insurer-level warnings | PASS |
| Senior age gates | PASS |
| Care Freedom 12L exclusion | PASS |
| Claims tie-break → Niva | PASS |
| Input validation (422) | PASS |
| CSV-backed (no DB) | PASS |

Run: `python scripts/audit_day6.py`

---

## Automated test coverage

```bash
venv\Scripts\python.exe -m pytest tests/ -q
# 65 passed
```

Key API tests in `tests/test_recommend_api.py`:
- `test_recommend_young_10l_returns_top_three`
- `test_senior_excludes_hdfc_and_young_star`
- `test_claims_heavy_flips_niva_to_top`
- `test_care_freedom_excluded_at_12l`

---

## What we did NOT validate

- Real user preference accuracy (no labelled dataset)
- Premium affordability (premiums blank)
- Hospital proximity for user’s city
- Plan-specific review fairness

See `LIMITATIONS.md`.

---

## Interview answer template

> "We validated behaviour with seven personas and 65 automated tests. We checked eligibility gates, fit spread across 15 policies, sparse-aware tie-break, and API contracts. We did not claim accuracy against ground truth because reviews are insurer-level proxies and premiums are unknown."
