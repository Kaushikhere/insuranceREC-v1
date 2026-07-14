# Limitations — Health Policy Recommender MVP

**Last updated:** 2026-07-13  
**Scope:** Honest boundaries of what this system can and cannot claim.

This document is for reviewers, users, and interviewers. Read it before treating outputs as financial advice.

---

## 1. People buy policies, not insurers — but reviews are insurer-level

**What we do:** Rank **51 named health policies** (30 core flagships) using brochure features (co-pay, PED, room rent, restoration, cover match, brochure v2 lifestyle fields).

**What reviews measure:** **Insurer-level** customer-reported experience from scraped snippets — not ratings of a specific plan name.

**Impact:**
- Care Supreme and Care Freedom share the same Care experience score.
- Niva Platinum+ and Titanium+ share the same Niva experience score.

**Mitigation:** Every API/UI result includes a warning: *"Experience scores are insurer-level proxies, not ratings of this specific plan name."*

**Not a bug for MVP** — it's a data constraint we disclose.

---

## 2. Sparse review evidence (n ≤ 5)

Of 30 insurer×aspect cells (5 insurers × 6 aspects), **7 are SPARSE** (≤5 review snippets).

| Aspect | Sparse insurers | Used in tie-break? |
|--------|-----------------|-------------------|
| Claims | None | Yes, when weighted |
| Customer Support | None | Yes |
| Transparency | Care, Niva (n≤5) | Yes — cells with n>5 only |
| **Hospital Network** | **4/5 insurers (n=1–4); Star n=6** | **Per-insurer: only Star when n>5** |
| App Experience | Niva (n=5) | Yes — cells with n>5 only |
| Pricing / Value | None | Yes |

**Impact:** Hospital-heavy personas can only reorder **Star Health** policies via hospital reviews; other insurers show sparse warnings. Per-insurer sparse cells are excluded from tie-break.

**Frozen decision:** See `decision.md` — Claims & Hospital official stats are **CONTEXT_ONLY**, never blended into rank.

---

## 3. Indicative premiums (reference profile)

`premium_indicative_annual` is filled for all 15 policies using a **reference profile** (age 28, 10L SI, metro, 1yr). See `docs/PREMIUM_METHODOLOGY.md`.

**Impact:**
- Budget filtering works when user supplies a budget
- Values are **estimated**, not live quotes (`verified=false`)
- `budget_strict=True` with very low budget may exclude all policies

**Mitigation:** UI/API warn when budget omitted; disclose indicative nature in demos.

---

## 4. Policy dataset is MVP-scale, not exhaustive

| Fact | Detail |
|------|--------|
| Active catalog | **51 policies** — 30 core + 21 specialized (`policies_expanded.csv`) |
| Insurers | Care, HDFC ERGO, ICICI Lombard, Niva Bupa, Star Health |
| Brochure v2 | NCB, OPD, daycare, maternity, wellness, consumables, global — base-plan annotations |
| Flagship review | PDF-validated for Care Supreme, Ultimate, HDFC Secure+, Niva Titanium+ — see `docs/validation/BROCHURE_ANNOTATION_REVIEW.md` |
| UINs | Some variant families share UIN (e.g. Niva Platinum+ / Titanium+) |
| Disclosure check | `policy_disclosure_check_expanded.csv` — partial |

**Impact:** Rankings are comparative within this catalog only, not "best policy in India." Expanding to 70–100 policies may shift distribution.

---

## 5. Policy fit features are brochure-derived

Scoring uses normalized brochure fields, not live quote engines:

- Cover match (exact slab vs over-slab)
- Co-pay %
- PED waiting years
- Room rent category (ACTUALS, ANY_ROOM, SINGLE_PRIVATE, SHARED, CAPPED, …)
- Restoration benefit tier
- Brochure v2: NCB, OPD, daycare, wellness, consumables, global (base plan only)
- Premium fit (skipped when unknown)

**Impact:** Optional riders (OPD add-ons, Claim Shield consumables, Safeguard, room modifiers) are **not** scored unless encoded in the base row. Feature weights are documented design choices — see `docs/EVALUATION.md`.

---

## 6. Hybrid ranking rules (v2-engine)

```
Primary:   policy_fit (brochure features)
In band:   indicative premium (lower first) within FIT_TIE_BAND = 0.01 of top fit
Tie-break: insurer experience — only on exact policy_fit ties (epsilon 0.001)
Sparse:    aspects with n ≤ 5 never enter tie-break
Mismatch:  Niva claims/support excluded from tie-break (corpus vs external validation)
Forbidden: policy_fit × completeness, IRDAI blending, hospital count blending
```

**Impact:** Experience rarely changes order. Premium separates leaders within the narrow band; reviews apply only when brochure fit scores are identical.

---

## 7. Sentiment / LLM pipeline is frozen

- **875** review×aspect rows in `gemini_review_aspect_sentiments_v3_rescored.csv`
- Aggregate baseline: `review_baseline_frozen.csv` (30 cells)
- **No live Gemini call** at recommendation time

**Do not rerun** Gemini for ranking consistency. See `docs/INSURER_ENGINE_FROZEN.md`.

---

## 8. What this is NOT

| Not this | Why |
|----------|-----|
| IRDAI-licensed advice | Academic/portfolio MVP |
| Personalized medical underwriting | Age + cover gates only |
| Hospital proximity check | No geo/network lookup |
| Live premium quote | Premiums not in CSV |
| Fraud or compliance system | Review scraping + heuristics |

---

## 9. Known persona behaviours (validated)

Documented in `docs/PERSONA_VALIDATION.md` and `docs/EVALUATION.md`. Summary (post–PDF validation, 51-policy catalog):

- **Young, 10L:** Care Supreme #1 (14/20 personas); Ultimate #2 on premium tie; HDFC Secure+ #3
- **12L cover:** Care Freedom still excluded (max 10L)
- **Senior 58+:** Star Health Premier #1 (base OPD for 50+ product)
- **High cover (₹20L+):** HDFC Secure+ can reach #1 on restoration + room fit
- **Claims-heavy:** Rank follows brochure fit; Niva claims corpus excluded from tie-break

---

## 10. Future work (out of MVP scope)

- Fill premiums and disclosure check fields
- Plan-specific reviews or policy-family tags
- Regional hospital panel lookup
- Auth, rate limits, production deployment
- Expand catalog beyond 15 policies

---

## References

| Doc | Purpose |
|-----|---------|
| `decision.md` | IRDAI / hospital context-only decision |
| `docs/INSURER_ENGINE_FROZEN.md` | Frozen review engine |
| `docs/MVP_ARCHITECTURE.md` | System design |
| `docs/EVALUATION.md` | Scoring weights, persona audit, v2 exit criteria |
| `docs/validation/BROCHURE_ANNOTATION_REVIEW.md` | PDF-backed flagship annotations |
| `app/services/why_not.py` | Per-policy lost-because / why-not explanations |
