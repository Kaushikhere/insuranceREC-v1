# Production Roadmap — Health Policy Recommender

**Last updated:** 2026-07-12  
**Current rating (self-assessment):** ~7.5/10 private demo · 6/10 regulated production platform

This document is the interview-facing plan for moving from portfolio MVP to a production-grade insurance comparison tool — **not** licensed insurance advice.

---

## Phase summary

| Phase | Timeline | Goal | Status |
|-------|----------|------|--------|
| **Phase 1** | 1–2 weeks | Trustworthy private demo | **In progress / largely complete** |
| **Phase 2** | ~1 month | Deployable MVP (ops + CI) | Planned |
| **Phase 3** | Semester | Insurance-grade data | Planned |
| **Phase 4** | Long-term | Regulated product | Out of scope for student project |

---

## Phase 1 — Trustworthy private demo (now)

### Completed in this phase

| Deliverable | Location |
|-------------|----------|
| v3 frozen sentiment baseline (875 rows) | `data/processed/gemini_review_aspect_sentiments_v3_rescored.csv` |
| Tests green (87 passing) | `tests/` |
| External validation signed off (87% non-sparse match) | `docs/validation/EXTERNAL_VALIDATION_RESULTS.md` |
| Indicative premiums (reference profile) | `data/policies/policies_expanded.csv`, `docs/PREMIUM_METHODOLOGY.md` |
| Policy fit v2 (named-ailment waiting + over-cover tiers) | `app/services/policy_fit_scorer.py` |
| Flagship disclosure checks (5 insurers) | `data/policies/policy_disclosure_check_expanded.csv` |
| Known limitations documented | `LIMITATIONS.md`, `decision.md` |

### Exit criteria

- [x] `pytest` and `scripts/run_mvp_audit.py` pass
- [x] External validation citeable in interviews
- [x] Budget field affects ranking when provided
- [x] Fit spread at top tier improved (fewer 0.950 ties)

---

## Phase 2 — Deployable MVP (~1 month)

### Engineering

| Item | Purpose |
|------|---------|
| GitHub Actions CI | `pytest` + `run_mvp_audit.py` on every push |
| Rate limiting | `slowapi` on `POST /api/v1/recommend` (~30/min/IP) |
| Production config | `ENVIRONMENT=production`, `DEBUG=false`, CORS allowlist |
| HTTPS deploy | Railway / Render + optional nginx |
| React production build | `npm run build` served via CDN or static mount |
| Structured logging | Request ID + latency on recommend path |

### Not required for Phase 2

- PostgreSQL in production (recommend path is CSV-only)
- Auth (read-only public comparison tool)
- Sentry / full APM

---

## Phase 3 — Insurance-grade data (semester)

| Item | Why |
|------|-----|
| Expand catalog to 50+ policies | Reduce "best among 15" limitation |
| Plan-tagged reviews | Fix insurer-level proxy problem |
| Corpus source balancing | Address Niva claims/support mismatch |
| Human spot-audit sample | Establish snippet-level accuracy |
| Live premium quote API | Replace indicative premiums |
| Geo hospital panel lookup | Context panel, not ranking input |

---

## Phase 4 — Regulated product (long-term)

| Item | Why |
|------|-----|
| Legal / compliance review | IRDAI scope, disclaimers, liability |
| Human-in-the-loop for advice | No fully automated "buy this" |
| Licensed distribution partnership | Cannot operate as insurer or broker without license |
| Underwriting integration | Age + cover gates are insufficient for real sales |

---

## What we will NOT claim

Aligned with [`LIMITATIONS.md`](../LIMITATIONS.md) and [`decision.md`](../decision.md):

1. **Not** "best health policy in India" — only best among supported catalog
2. **Not** IRDAI-licensed financial advice
3. **Not** live premium quotes (until Phase 3)
4. **Not** plan-specific review scores (insurer-level proxy today)
5. **Not** blending IRDAI CSR or hospital counts into ranking
6. **Not** hiding Niva sentiment mismatches — document in [`EXTERNAL_VALIDATION_RESULTS.md`](validation/EXTERNAL_VALIDATION_RESULTS.md)

---

## Production readiness layers

```text
Engineering ops     ████████░░  Phase 2
Data trust          ███████░░░  Phase 1 done, Phase 3 for Niva/corpus
Product completeness ███████░░░  Premiums added; catalog still 15
Regulatory          ███░░░░░░░  Phase 4
```

---

## Interview one-liners

| Question | Answer |
|----------|--------|
| Production rating today? | ~7.5/10 private demo; 6/10 regulated platform — data and compliance gaps, not API architecture |
| Biggest gap? | Data completeness: catalog size, corpus balance, live premiums |
| Why Niva ranks high for claims-heavy users? | Review-snippet sentiment, not Ombudsman volume — documented mismatch |
| Would you deploy publicly? | As informational comparison with disclaimers after Phase 2; not as licensed advice |

---

## References

- [`MVP_DEPLOYMENT.md`](MVP_DEPLOYMENT.md) — local run
- [`PREMIUM_METHODOLOGY.md`](PREMIUM_METHODOLOGY.md) — indicative premium profile
- [`INTERVIEW_GUIDE.md`](INTERVIEW_GUIDE.md) — demo personas + production Q&A
