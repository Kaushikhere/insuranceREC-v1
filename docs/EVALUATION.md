# Evaluation & Scoring Model — v2 Engine

**Last updated:** 2026-07-13  
**Branch:** `v2-engine`  
**Status:** Ranking engine mature; brochure annotations PDF-validated; why-not + trust UX shipped. Tagged **v2.0** (optional human labels remain future work).

This document explains **how** policies are ranked, **why** weights were chosen, and **what** the 20-persona audit shows after conservative brochure corrections. It is the interview-facing answer to: *"Why did HDFC rank below Care?"*

---

## 1. Design principle

```text
Official brochure (base plan only)
        ↓
Structured CSV annotations
        ↓
Weighted policy_fit (design choices — not objective truth)
        ↓
Premium within FIT_TIE_BAND
        ↓
Experience on exact fit ties only
```

**We do not tune weights to make a particular insurer win.** When rankings shifted after Phase 1d, we fixed **annotations** (add-on vs base), not the algorithm.

---

## 2. Ranking pipeline

| Step | Rule | Constant |
|------|------|----------|
| 1. Eligibility | Age, SI menu, cover slab, budget gates | `policy_eligibility.py` |
| 2. Policy fit | Weighted mean of known brochure features | `policy_fit_scorer.py` |
| 3. Premium band | Cheaper indicative premium wins if within band of top fit | `FIT_TIE_BAND = 0.01` |
| 4. Experience tie-break | Insurer review scores — **only on exact fit ties** (ε 0.001) | `hybrid_recommender.py` |

**Forbidden:** `policy_fit × completeness`, IRDAI stat blending, hospital-count blending, Niva claims/support in tie-break (corpus mismatch).

---

## 3. Feature weights (subjective — documented)

Default weights in `PolicyFitWeights` (`app/services/policy_fit_scorer.py`). Active weights are **normalized** to sum to 1 across features with weight > 0.

| Feature | Raw weight | Rationale |
|---------|------------|-----------|
| Cover match | 1.0 | Core purchase intent — wrong SI slab is disqualifying |
| No co-pay | 1.0 | Direct out-of-pocket impact at claim time |
| PED waiting | 1.0 | Major gate for buyers with existing conditions |
| Room rent | 1.0 | Proportionate deduction risk on capped room |
| Restoration | 1.0 | Repeat-claim protection — flagship differentiator |
| Named ailment waiting | 0.5 | Important but secondary to PED |
| NCB benefit | 0.35 | Long-term value; not first-year purchase driver |
| OPD cover | 0.3 | Lifestyle benefit; often available as rider |
| Daycare cover | 0.25 | Table-stakes on modern products |
| Wellness benefit | 0.25 | Secondary to hospital indemnity |
| Consumables cover | 0.2 | High value when in base; usually rider |
| Global cover | 0.15 | Niche for average ₹10L individual buyer |
| Maternity | 0.0 | Disabled for default individual persona |
| Premium fit | 0.0 | Premium handled in rank step 3, not fit score |

**Why `global_cover = 0.15`?** International treatment is a real benefit but rarely the primary driver for a domestic ₹10L individual policy. The weight is intentionally modest. If two products differ only on global cover, fit moves ~0.05–0.08 — not enough to flip a 0.10 restoration gap.

**No objectively correct weights exist.** Any rule-based recommender makes these trade-offs explicit. Ours are frozen until human-label calibration (optional v2 item).

---

## 4. Feature score scales

### Core brochure fields

| Field | Score range | Notes |
|-------|-------------|-------|
| Cover match | 0.0–1.0 | Exact slab = 1.0; over-slab penalized (0.8 → 0.65) |
| Co-pay | 0.0–1.0 | `1 - co_pay_pct/100` |
| PED waiting | 0.75–1.0 | 3y standard → 0.75 |
| Named ailment | 0.75–1.0 | 2y → 0.9 |
| Room rent | 0.0–1.0 | `ACTUALS_NO_SUBLIMIT=1.0`, `ANY_ROOM=0.97`, `ACTUALS=0.96` |
| Restoration | tier map | See `restoration_tiers.py` (0.5–1.0) |

### Brochure v2 tiers (`brochure_features.py`)

| Tier | OPD / Wellness score | NCB score | Consumables / Global |
|------|---------------------|-----------|----------------------|
| NONE | 0.0 | — | 0.0 |
| BASIC / LIMITED | 0.7 | 0.7 | NO → 0.35 |
| ENHANCED / YES | 1.0 | 1.0 | YES → 1.0 |
| UNKNOWN | skipped | skipped | skipped |

**Base-plan rule:** Riders and add-ons are annotated BASIC/NO unless bundled in the default catalog row. See `docs/validation/BROCHURE_ANNOTATION_REVIEW.md`.

---

## 5. 20-persona audit (post-PDF validation)

**Artifact:** `data/validation/persona_top3_audit.json`  
**Script:** `scripts/audit_top3_grid.py`

### #1 frequency

| Policy | Count | Interpretation |
|--------|------:|----------------|
| Care Supreme | 14/20 | Strong base restoration + room + no co-pay |
| Star Health Premier | 4/20 | Seniors only (age 50+) — base OPD in brochure |
| HDFC Optima Secure+ | 2/20 | High-cover personas (₹20L+) |

### #2 / #3

| Policy | Role |
|--------|------|
| Ultimate Care | #2 in 14/20 — ties Supreme on fit; loses on premium |
| HDFC Secure+ | #3 in 12/20 — restore + room; no fake ENHANCED OPD |

### Example: why HDFC ranks below Care (age 28, ₹10L)

| Feature | Care Supreme | HDFC Secure+ | Fit impact |
|---------|--------------|--------------|------------|
| Restoration | 1.00 (unlimited auto-recharge) | 0.95 (unlimited restore) | Care higher |
| Room rent | 1.00 (no sublimit) | 0.96 (actuals) | Care higher |
| OPD | BASIC (0.7) | BASIC (0.7) | Tie |
| Premium | ₹15,800 | ₹19,200 | — |

**Defensible answer:** HDFC scores lower on weighted restoration and room features in our model, validated against official brochures — not because we wanted Care to win.

---

## 6. Known limitations (accepted)

| Area | Risk | Mitigation |
|------|------|------------|
| Ranking algorithm | 🟢 Very low | Hierarchical rank tested; 106 tests pass |
| Review/NLP integration | 🟢 Very low | Frozen v3 corpus; external validation signed off |
| Brochure annotations | 🟢 Low | Flagship PDF review complete |
| Feature weights | 🟡 Medium | Documented here; optional human-label calibration |
| Catalog completeness | 🟡 Medium | 51 policies (30 core); not exhaustive market |

### Notes for future expansion

- **Star wins seniors only** — likely correct (base OPD in Health Premier for 50+). Do not force-rank; note for catalog expansion.
- **51 → 70–100 policies** — distribution will shift as new products enter; re-run persona grid after major catalog adds.
- **Duplicate brochure clones** — some ICICI variants share identical v2 annotations; audit flags "duplicate brochure annotation" in lost-because output.

---

## 7. Reproducing evaluation

```powershell
.\venv\Scripts\python.exe scripts/enrich_policies_brochure_v2.py
.\venv\Scripts\python.exe scripts/validate_policies_csv.py
.\venv\Scripts\python.exe scripts/audit_top3_grid.py
.\venv\Scripts\python.exe scripts/audit_top10_lost_because.py
.\venv\Scripts\python.exe scripts/audit_persona_tiebreak.py
.\venv\Scripts\python.exe -m pytest tests/ -q
```

---

## 8. v2.0 exit criteria

- [x] Brochure schema v2 + 51-policy catalog
- [x] Hierarchical rank (fit → premium → experience)
- [x] Flagship PDF annotation review
- [x] 20-persona audit with explainable podium
- [x] Scoring assumptions documented (this file)
- [x] Why-not panel (API + frontend)
- [ ] Optional: 200 human labels + agreement report (out of v2.0 scope)
- [x] Tag `v2.0`

---

## References

| Doc | Purpose |
|-----|---------|
| `docs/validation/BROCHURE_ANNOTATION_REVIEW.md` | PDF-backed flagship verdicts |
| `docs/PERSONA_VALIDATION.md` | Persona definitions |
| `LIMITATIONS.md` | User-facing honesty boundaries |
| `docs/validation/EXTERNAL_VALIDATION_RESULTS.md` | Review corpus validation |
| `app/services/policy_fit_scorer.py` | Weights + score functions |
| `app/constants/restoration_tiers.py` | Restoration ladder |
