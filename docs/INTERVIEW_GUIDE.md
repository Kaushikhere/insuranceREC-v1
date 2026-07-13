# Interview Guide — Health Policy Recommender MVP

Quick reference for demos, viva, and portfolio review.

---

## 30-second pitch

> A hybrid health insurance **policy** recommender for 5 insurers and 15 plans. It ranks by **brochure fit** first, then **indicative premium** within a 0.01 band, then **customer review experience** only on **exact** fit ties — with warnings when data is sparse, insurer-level, or corpus-mismatched (Niva claims/support).

---

## Why policies, not insurers?

People buy **named plans** (Care Supreme vs Care Freedom), not just a brand. Brochure features differ per plan. Reviews are only at **insurer level**, so we rank on policy fit and use reviews cautiously as secondary context.

---

## Architecture (one breath)

```
Form → FastAPI → Eligibility → Policy Fit → Premium → Experience (exact ties) → Top 3 + warnings
```

Data: frozen CSVs. No live LLM on each request.

---

## Key numbers

| Metric | Value |
|--------|------:|
| Insurers | 5 |
| Policies | 15 |
| Review aspects | 6 |
| Frozen review rows | 875 |
| Insurer×aspect cells | 30 (7 sparse) |
| Tests | 98 |
| Fit tie band | 0.01 |

---

## Ranking rules (memorize)

1. **Primary:** `policy_fit` from brochure features  
2. **Never:** `policy_fit × completeness`  
3. **In band (0.01):** cheaper indicative premium ranks higher  
4. **Tie-break:** experience only on **exact** policy_fit ties (epsilon 0.001)  
5. **Sparse:** per-insurer cells with n≤5 **excluded** from tie-break (Star hospital n=6 is usable)  
6. **Corpus mismatch:** Niva claims/support **excluded** from tie-break (`corpus_mismatch.py`)  
7. **IRDAI / hospital counts:** context only — **not** in rank (`decision.md`)

---

## Demo personas

| Persona | Show this |
|---------|-----------|
| Age 28, 10L | Niva Platinum+ / Care Supreme tier (~0.945 fit); 15 eligible |
| Age 62 | HDFC Optima Secure+ + Young Star **excluded** |
| Cover 12L | Care Freedom **excluded** (max 10L) |
| Claims weight 5 | **Niva** top 3 (tie-break flip) |

---

## Honest limitations (say these proactively)

1. Reviews ≠ specific plan names (insurer proxy)  
2. Hospital reviews sparse for 4/5 insurers — per-cell tie-break exclusion  
3. Indicative premiums only (reference profile) — not live quotes  
4. 15-policy catalog — MVP, not full market  
5. Not financial advice / not IRDAI-licensed  
6. Niva claims/support: engine Positive vs public Negative — disclose in demos  

Full list: `LIMITATIONS.md`

---

## Likely questions & answers

**Q: Why Gemini?**  
A: Chosen after v3 disagreement audit vs RoBERTa for context sensitivity. Corpus is **frozen**; no per-request LLM. Human GT accuracy not established.

**Q: Why not rank by star ratings?**  
A: Star ratings mix everything. We separate **policy brochure fit** from **aspect-tagged review experience** and weight user priorities.

**Q: What would you add next?**  
A: See `docs/PRODUCTION_ROADMAP.md` — Phase 2 deploy/CI, Phase 3 catalog + corpus balance, Phase 4 regulatory.

**Q: Production readiness rating?**  
A: ~7.5/10 as a private informational demo after Phase 1; ~6/10 as a regulated insurance platform. Engineering is solid; gaps are data completeness (catalog, corpus balance, live premiums) and compliance — not API design.

**Q: Would you deploy this publicly?**  
A: As a **comparison tool with disclaimers** — yes after Phase 2 (HTTPS, rate limits, CI). As **licensed insurance advice** — no; needs Phase 4 legal review and human-in-the-loop.

**Q: Why does Niva rank high for claims-heavy users?**  
A: The engine uses review-snippet sentiment, not IRDAI CSR or Ombudsman volume. External validation found Niva claims/support labeled Positive in corpus but Mixed–Negative publicly — we document this in `docs/validation/EXTERNAL_VALIDATION_RESULTS.md`.

**Q: How did you validate?**  
A: Two layers — (1) behavioural: 7 personas, 87 tests, API audit (`scripts/run_mvp_audit.py`); (2) external sentiment: compared frozen aspect labels against independent public reviews (Play Store, Reddit, PolicyBazaar) using a 10-level prompt framework (`docs/EXTERNAL_SENTIMENT_VALIDATION.md`). Target ≥80% agreement on non-sparse cells (achieved 87%).

**Q: How do you know the sentiment labels aren't arbitrary?**  
A: We exported the frozen 5×6 label matrix and ran blind comparison prompts against public consensus. Documented MATCH/PARTIAL/MISMATCH per insurer×aspect in `docs/validation/EXTERNAL_VALIDATION_RESULTS.md`.

---

## Run commands

```powershell
venv\Scripts\uvicorn.exe app.main:app --reload
venv\Scripts\python.exe scripts\run_mvp_audit.py
```

- UI: http://127.0.0.1:8000/api/v1/recommend/page  
- Docs: http://127.0.0.1:8000/docs  

---

## Files to point reviewers to

| File | Why |
|------|-----|
| `README.md` | Entry |
| `LIMITATIONS.md` | Trust |
| `docs/MVP_ARCHITECTURE.md` | Design |
| `app/services/hybrid_recommender.py` | Core logic |
| `tests/test_recommend_api.py` | API contract |
| `docs/PRODUCTION_ROADMAP.md` | Production path |
| `docs/PREMIUM_METHODOLOGY.md` | Indicative premiums |
