# MVP Architecture — Hybrid Health Policy Recommender

**Status:** Days 1–6 complete. Day 7 documentation.  
**Principle:** Policy fit first. Customer experience second. Honest warnings always.

---

## One-sentence pitch

> People buy **policies**, not insurers — so brochure suitability ranks first; insurer-level review experience only breaks ties within a narrow band.

---

## Vertical slice

```mermaid
flowchart TD
    U[User] --> UI[HTML Form /api/v1/recommend/page]
    UI --> API[POST /api/v1/recommend]
    API --> H[hybrid_recommender.recommend_policies]

    H --> E[Day 3: policy_eligibility]
    H --> F[Day 4: policy_fit_scorer]
    H --> X[Day 1: insurer experience matrix]

    E --> CSV1[(policies_expanded.csv\n15 policies)]
    X --> CSV2[(review_baseline_frozen.csv\n30 cells)]

    E --> ELIG{Eligible?}
    ELIG -->|No| EX[Excluded + reason]
    ELIG -->|Yes| F

    F --> RANK[Rank by policy_fit]
    RANK --> TB{Within FIT_TIE_BAND\n0.01 of top?}
    TB -->|Yes| PREM[Premium value sort]
  TB -->|No| OUT[Keep fit order]
    PREM --> XP{Exact policy_fit tie?}
    XP -->|Yes + n>5 aspects| TB2[Sparse-aware experience tie-break]
    XP -->|No| OUT2[Keep premium order]

    TB2 --> TOP[Top 3 + reasons + warnings]
    OUT --> TOP
    OUT2 --> TOP
    EX --> TOP
    TOP --> UI
```

---

## Layer responsibilities

| Layer | Module | Input | Output |
|-------|--------|-------|--------|
| **UI** | `app/static/recommend.html` | Age, cover, budget, aspect sliders | Calls API, renders cards |
| **API** | `app/api/v1/recommend.py` | JSON `RecommendRequest` | `RecommendResponse` |
| **Eligibility** | `policy_eligibility.py` | Age, cover, budget | Eligible / excluded + `selected_cover` |
| **Policy fit** | `policy_fit_scorer.py` | Brochure features | `policy_fit` 0–1, `completeness` separate |
| **Experience** | `insurer_recommender.py` | Frozen 30-cell matrix | Insurer scores per aspect |
| **Hybrid** | `hybrid_recommender.py` | All above | Top N, reasons, warnings |

---

## Ranking formula

### Primary — Policy Fit (Day 4)

```
policy_fit = Σ(w_f × score_f) / Σ(w_f)   [known features only]
```

Features: cover match, co-pay, PED, room rent, restoration, premium (optional).

**Completeness** = fraction of requested features with known values.  
**Never** multiply: `policy_fit × completeness`.

### Secondary — Hierarchical reorder (v2-engine)

Within `policy_fit ≥ top_fit - 0.01`:

1. Sort by **indicative premium** (lower first), then
2. On **exact** policy_fit ties only (epsilon 0.001), apply experience:

```
experience_score = Σ(w_a × s_i,a) / Σ(w_a)   [aspects with n > 5 only; corpus-mismatch excluded]
```

- `s_i,a` = avg signed sentiment for insurer `i`, aspect `a`
- Reviews are **insurer-level**, not plan-specific
- Niva claims/support cells excluded from tie-break (`corpus_mismatch.py`)

---

## Data flow (no live LLM at request time)

```
Offline (frozen):
  Reviews → Gemini batch → gemini_review_aspect_sentiments_v2_rescored.csv
                        → review_baseline_frozen.csv

Online (per request):
  User JSON → CSV policies + CSV baseline → Python engine → JSON response
```

PostgreSQL is used by `/health` and `/reviews` but **not required** for `/api/v1/recommend`.

---

## Insurers and catalog

| Insurer | Policies in catalog |
|---------|---------------------|
| Care Health Insurance | Supreme, Advantage, Freedom |
| HDFC ERGO Health | Optima Secure+, Optima Secure, Optima Restore |
| ICICI Lombard Health | Elevate, Health AdvantEdge, MaxProtect |
| Niva Bupa Health | ReAssure 2.0 Platinum+, Titanium+, Aspire |
| Star Health | Super Star, Comprehensive, Young Star |

**Active file:** `data/policies/policies_expanded.csv`

---

## API surface (Day 6)

| Method | Path | Purpose |
|--------|------|---------|
| `GET` | `/api/v1/recommend/page` | Browser UI |
| `GET` | `/api/v1/recommend/options` | Aspect labels, cover slabs |
| `POST` | `/api/v1/recommend` | Run recommendation |
| `GET` | `/docs` | Swagger UI |

---

## Test coverage

| Suite | Tests | What it guards |
|-------|-------|----------------|
| `test_policy_eligibility.py` | 14 | Age, cover, budget gates |
| `test_policy_fit_scorer.py` | 9 | Fit vs completeness |
| `test_hybrid_recommender.py` | 8 | Tie-break, sparse rules |
| `test_recommend_api.py` | 8 | HTTP contract |
| `test_insurer_recommender_baseline.py` | 8 | Frozen insurer engine |
| **Total** | **65** | |

Audit script: `scripts/audit_day6.py` (11 checks).

---

## Design decisions (frozen)

1. **Policy-first ranking** — not insurer-first
2. **Sparse aspects excluded** from tie-break (n ≤ 5)
3. **IRDAI / hospital counts** — context only (`decision.md`)
4. **UNKNOWN premium** — skip, don't score as 0.5
5. **Warnings don't change rank** — explainability only

---

## What we deliberately did NOT build

- React frontend (simple HTML sufficient for MVP)
- JWT auth on recommend endpoint
- Live Gemini per request
- Full 12-week microservices deployment (see `docs/MVP_DEPLOYMENT.md` for local run)

---

## Related docs

- `LIMITATIONS.md` — honest caveats
- `docs/PERSONA_VALIDATION.md` — expected behaviour per persona
- `docs/INSURER_ENGINE_FROZEN.md` — review layer freeze
- `decision.md` — external data policy
