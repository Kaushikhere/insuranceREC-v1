# insuranceREC — Hybrid Health Policy Recommender

A portfolio MVP that recommends **health insurance policies** (not just insurers) by combining brochure-based **policy fit** with **customer-reported review experience** as a tie-break only.

> People buy policies, not insurers. Policy suitability ranks first. Reviews break ties — with honest warnings.

**5 insurers · 6 review aspects · 15 policies · Top 3 recommendations**

---

## Quick start

```powershell
cd c:\Users\Lenovo\Desktop\insuranceREC
venv\Scripts\uvicorn.exe app.main:app --reload
```

Open:
- **UI:** http://127.0.0.1:8000/api/v1/recommend/page
- **API docs:** http://127.0.0.1:8000/docs

Full setup: [`docs/MVP_DEPLOYMENT.md`](docs/MVP_DEPLOYMENT.md)

---

## How it works

```
User → HTML form → POST /api/v1/recommend
                        ↓
              Eligibility (age, cover, budget)
                        ↓
              Policy fit (brochure features)
                        ↓
              Premium value (in band, FIT_TIE_BAND=0.01)
                        ↓
              Experience tie-break (exact fit ties only; sparse-aware)
                        ↓
              Top 3 + reasons + warnings
```

Architecture detail: [`docs/MVP_ARCHITECTURE.md`](docs/MVP_ARCHITECTURE.md)

---

## API

### `POST /api/v1/recommend`

```json
{
  "age": 28,
  "cover_wanted": 1000000,
  "budget_annual": 30000,
  "experience_weights": {
    "claims": 5,
    "customer_support": 1,
    "transparency": 1,
    "hospital_network": 1,
    "app_experience": 1,
    "pricing_value": 1
  }
}
```

Returns top 3 policies with `policy_fit`, `reasons`, `warnings`, and `excluded` list.

Other routes:
- `GET /api/v1/recommend/options` — form metadata
- `GET /api/v1/recommend/page` — browser UI

---

## Project status (MVP)

| Phase | Status |
|-------|--------|
| Review pipeline (Gemini, frozen) | ✅ Complete |
| Day 1 — Insurer engine | ✅ Complete |
| Day 2 — Policy dataset (15 policies) | ✅ Complete |
| Day 3 — Eligibility | ✅ Complete |
| Day 4 — Policy fit | ✅ Complete |
| Day 5 — Hybrid recommender | ✅ Complete |
| Day 6 — API + UI | ✅ Complete |
| Day 7 — Documentation + Docker | ✅ Complete |
| Premiums / disclosure deep-dive | ⏳ Phase 1 premiums done; see `docs/PREMIUM_METHODOLOGY.md` |
| Screenshots / cloud deploy | ⏳ User action |

**Tests:** 87 passing · **Full audit:** `python scripts/run_mvp_audit.py`

---

## Key files

```
app/
  api/v1/recommend.py       # Day 6 API
  services/
    hybrid_recommender.py   # Day 5 orchestration
    policy_fit_scorer.py    # Day 4 ranking
    policy_eligibility.py   # Day 3 filters
    insurer_recommender.py  # Day 1 experience
  static/recommend.html     # Day 6 UI

data/
  policies/policies_expanded.csv          # 15 policies (active)
  processed/review_baseline_frozen.csv    # insurer experience (frozen)

docs/
  MVP_ARCHITECTURE.md
  PERSONA_VALIDATION.md
  MVP_DEPLOYMENT.md
  INTERVIEW_GUIDE.md
  PRODUCTION_ROADMAP.md
  INSURER_ENGINE_FROZEN.md

Dockerfile / docker-compose.yml   # MVP container run
scripts/run_mvp_audit.py          # One-command audit
scripts/sync_legacy_policies.py   # Sync policies.csv when unlocked

LIMITATIONS.md              # Read before demoing
decision.md                 # IRDAI / hospital = context only
```

---

## Insurers & policies

| Insurer | Policies |
|---------|----------|
| Care Health Insurance | Supreme, Advantage, Freedom |
| HDFC ERGO Health | Optima Secure+, Optima Secure, Optima Restore |
| ICICI Lombard Health | Elevate, Health AdvantEdge, MaxProtect |
| Niva Bupa Health | ReAssure 2.0 Platinum+, Titanium+, Aspire |
| Star Health | Super Star, Comprehensive, Young Star |

---

## Important limitations

1. **Reviews are insurer-level** — not plan-specific (Care Supreme = Care Freedom experience score)
2. **Hospital aspect is mostly sparse** (4/5 insurers n≤5) — excluded from tie-break per insurer cell
3. **Premiums blank** — budget mostly `UNKNOWN`
4. **15-policy catalog** — MVP scale, not exhaustive market coverage
5. **No live LLM** at request time — frozen CSV baseline

Full list: [`LIMITATIONS.md`](LIMITATIONS.md)

---

## Validation

Two layers:

1. **Behavioural** — seven personas confirm engine logic (eligibility, tie-break, exclusions). See [`docs/PERSONA_VALIDATION.md`](docs/PERSONA_VALIDATION.md).
2. **External sentiment** — compare frozen aspect labels against independent public opinion before deployment. See [`docs/EXTERNAL_SENTIMENT_VALIDATION.md`](docs/EXTERNAL_SENTIMENT_VALIDATION.md).

Example persona behaviours:
- Age 62 → HDFC Optima Secure+ and Young Star **excluded**
- Cover 12L → Care Freedom **excluded** (max 10L)
- Claims-heavy weights → **Care Supreme** stays #1 (v2 corpus-mismatch guard on Niva)

```powershell
venv\Scripts\python.exe scripts\run_mvp_audit.py
venv\Scripts\python.exe scripts\export_validation_baseline.py   # export labels for external comparison
```

Record external validation findings in [`docs/validation/EXTERNAL_VALIDATION_RESULTS.md`](docs/validation/EXTERNAL_VALIDATION_RESULTS.md).

Interview prep: [`docs/INTERVIEW_GUIDE.md`](docs/INTERVIEW_GUIDE.md)

---

## Screenshots (portfolio)

After starting the server, capture:
1. Recommend UI with results
2. Swagger `/docs` page
3. Senior persona exclusions
4. Claims-heavy Niva flip

Save to `docs/screenshots/` — see [`docs/screenshots/README.md`](docs/screenshots/README.md).

---

## What not to rerun

- Gemini sentiment corpus (frozen — 875 rows)
- Review retagging or baseline rebuild
- Days 1–6 engine code (complete)

---

## Tech stack

- **Python 3.11+** · **FastAPI** · **Pydantic**
- **PostgreSQL** (optional — regions/reviews only; recommend uses CSV)
- **Gemini** (offline batch only, frozen)

---

## License / disclaimer

Academic portfolio project. **Not financial advice.** Not IRDAI-licensed. Use `LIMITATIONS.md` when presenting or interviewing.
