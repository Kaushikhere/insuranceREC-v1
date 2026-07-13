# Insurer Engine — Frozen (Day 1, v3 baseline)

**Frozen on:** 2026-07-12 (v3 rescored corpus adopted)  
**Status:** Do not rerun Gemini, retag reviews, or change the 875 evidence rows.

## Purpose

Answer: *"Based on customer-reported review experience, which insurer best matches this user's aspect priorities?"*

This is **not** ground truth about insurer quality. It is a weighted summary of scraped review snippets.

## Ranking formula (unchanged)

```
R_i = sum_a (w_a * s_{i,a})
```

- `w_a` — user aspect weights, normalized to sum 1
- `s_{i,a}` — `avg_signed_score` = customer-reported experience for insurer `i`, aspect `a`

**No** MIN_N gate in ranking. **No** IRDAI blending. **No** external hospital counts in score.

## Canonical frozen files

| File | Role |
|------|------|
| `data/processed/gemini_review_aspect_sentiments_v3_rescored.csv` | 875 review×aspect evidence rows |
| `data/processed/review_baseline_frozen.csv` | Immutable copy of 30-cell aggregate |
| `data/processed/gemini_insurer_aspect_sentiment_v3_rescored.csv` | Active aggregate (same data as frozen baseline) |

Policy reference in code: `app/constants/sentiment_policy.py`

## Production API surface

```python
from app.services.insurer_recommender import recommend_insurers

result = recommend_insurers(weights, persona_name="...")
# result.top3      — top 3 insurers by R_i
# result.warnings  — sparse-evidence warnings (do not change ranking)
# result.rankings  — full ordered list
```

Lower-level: `rank_insurers()` — same formula, full rankings only.

## Sparse-evidence guardrail (Day 1)

Emit a warning when **all** of:

1. Insurer is in **top 3**
2. Aspect normalized weight `>= 0.20`
3. Review snippet count `n <= 5`

Constants: `SPARSE_MAX_N = 5`, `SPARSE_WEIGHT_WARNING_THRESHOLD = 0.20`

Warnings **do not** change `R_i`. They flag cells where a strong recommendation claim would be unreliable.

### Evidence chain for threshold

```
insurer_aspect_evidence_audit.csv → 7/30 cells SPARSE (n<=5)
        ↓
phase2b_sparse_stress_test.csv → 4/7 persona #1 changes if sparse cells removed
        ↓
Guardrail: warn, do not auto-exclude from ranking
```

## Phase 2B diagnostic only

`rank_insurers_sparse_excluded()` — per-insurer drops `n<=5` cells and renormalizes weights. **Experimental.** Used in `scripts/run_phase2b_stability_experiments.py`. Not used in production ranking.

## External data

Per `decision.md`:

- **Claims** IRDAI metrics: CONTEXT_ONLY (not in ranking)
- **Hospital** national counts: CONTEXT_ONLY (not in ranking)
- Week 2 may add hospital **context panels** — still not blended into `R_i`

## Insurers and aspects

5 insurers × 6 aspects = 30 cells. See `data/processed/insurer_aspect_evidence_audit.csv`.

Critical weak cells (hospital): **4/5 insurers** `n = 1–4`; **Star Health** `n = 6` (usable for tie-break).

## What changes in Week 1 Day 5+

The **hybrid policy recommender** ranks **policies** by Policy Fit first. This insurer engine becomes a **secondary** experience signal for tie-break and explanation — with sparse cells excluded from tie-break when `n <= 5` **per insurer**.

This document governs the **insurer experience layer only**.
