# MVP Deployment — Local Run

**Scope:** Run the health policy recommender locally for demo, portfolio, or interview.  
**Not covered here:** Full production stack with Celery, Redis, multi-region deploy.

---

## Prerequisites

- Python 3.11+ (project tested on 3.14)
- Virtual environment with dependencies installed

---

## First-time setup

```powershell
cd c:\Users\Lenovo\Desktop\insuranceREC

# Create venv (if not exists)
python -m venv venv

# Install dependencies
venv\Scripts\pip.exe install -r requirements.txt
venv\Scripts\pip.exe install pytest
```

**No `.env` required for recommendations** — the recommend path reads frozen CSVs only.

Optional `.env` keys (for other routes / sentiment tooling):
- `DATABASE_URL` — for `/health`, `/reviews`, `/regions`
- `GOOGLE_API_KEY` — only if rerunning Gemini (frozen; not needed for MVP demo)

---

## Run the server

```powershell
cd c:\Users\Lenovo\Desktop\insuranceREC
venv\Scripts\uvicorn.exe app.main:app --reload --host 127.0.0.1 --port 8000
```

---

## URLs

| URL | What |
|-----|------|
| http://127.0.0.1:8000/ | API root (links to UI + docs) |
| http://127.0.0.1:8000/api/v1/recommend/page | **Recommend UI** |
| http://127.0.0.1:8000/docs | Swagger — try `POST /api/v1/recommend` |
| http://127.0.0.1:8000/health | Health check (needs PostgreSQL for "healthy") |

**Note:** `/api/v1/recommend` works **without PostgreSQL**. `/health` may show `degraded` if DB is down — that's fine for the recommender demo.

---

## Quick API test (curl / PowerShell)

```powershell
Invoke-RestMethod -Method POST -Uri "http://127.0.0.1:8000/api/v1/recommend" `
  -ContentType "application/json" `
  -Body '{"age": 28, "cover_wanted": 1000000, "persona_name": "demo"}'
```

Claims-heavy persona:

```powershell
$body = @{
  age = 28
  cover_wanted = 1200000
  experience_weights = @{
    claims = 5
    customer_support = 1
    transparency = 1
    hospital_network = 1
    app_experience = 1
    pricing_value = 1
  }
} | ConvertTo-Json -Depth 3

Invoke-RestMethod -Method POST -Uri "http://127.0.0.1:8000/api/v1/recommend" `
  -ContentType "application/json" -Body $body
```

---

## Run tests & audit

```powershell
venv\Scripts\python.exe -m pytest tests/ -q
venv\Scripts\python.exe scripts/audit_day6.py
venv\Scripts\python.exe scripts/validate_policies_csv.py
```

---

## Screenshots for portfolio

Capture after starting the server:

1. **UI** — http://127.0.0.1:8000/api/v1/recommend/page (form + results)
2. **Swagger** — http://127.0.0.1:8000/docs (`POST /api/v1/recommend`)
3. **Senior persona** — age 62 → show excluded HDFC + Young Star
4. **Claims-heavy** — claims slider 5 → Niva top 3

Save to `docs/screenshots/` (create folder when capturing).

---

## Data files (read-only at runtime)

| File | Role |
|------|------|
| `data/policies/policies_expanded.csv` | 15 policies (active) |
| `data/processed/review_baseline_frozen.csv` | Insurer experience |
| `data/policies/INSURER_NAME_MAP.csv` | Insurer name join |

Do not rerun Gemini for demos. See `docs/INSURER_ENGINE_FROZEN.md`.

---

## Troubleshooting

| Issue | Fix |
|-------|-----|
| `ModuleNotFoundError: fastapi` | Activate venv; `pip install -r requirements.txt` |
| Port 8000 in use | `--port 8001` |
| UI blank / fetch error | Ensure server running; check browser console |
| Only 5 policies in results | Confirm `policies_expanded.csv` exists; loader prefers it |

---

## Docker (MVP)

Build and run API only (no DB required for recommend):

```powershell
docker build -t insurance-rec .
docker run --rm -p 8000:8000 insurance-rec
```

Full stack with PostgreSQL:

```powershell
docker compose up --build
```

Recommend UI: http://127.0.0.1:8000/api/v1/recommend/page

---

## Production (Phase 2)

Environment variables:

| Variable | Example | Purpose |
|----------|---------|---------|
| `ENVIRONMENT` | `production` | Disables debug OpenAPI quirks |
| `DEBUG` | `false` | Production mode |
| `CORS_ORIGINS` | `https://app.example.com` | Comma-separated frontend origins |
| `DATABASE_URL` | PostgreSQL URL | Optional; `/health` only |

Rate limits: `POST /api/v1/recommend` and `/compare` — **30 requests/minute/IP** (`slowapi`).

### React production build

```powershell
cd frontend
npm install
npm run build
```

Serve `frontend/dist` via static hosting (Vercel/Netlify) with `VITE_API_BASE` pointing to your API URL, or proxy through nginx.

### Cloud deploy

- **Docker:** `docker build -t insurance-rec . && docker run -p 8000:8000 -e ENVIRONMENT=production insurance-rec`
- **Render:** see [`render.yaml`](../render.yaml) blueprint
- **CI:** GitHub Actions runs `pytest` + `run_mvp_audit.py` on push (`.github/workflows/ci.yml`)

---

## Production (future, out of MVP)

- HTTPS reverse proxy (nginx)
- Optional auth on write routes; recommend can stay public read-only
- Cloud hosting (Railway, Render, AWS, etc.)
