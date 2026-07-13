# insuranceREC — React Frontend

Vite + React + TypeScript UI for the hybrid health policy recommender.

## Prerequisites

- Node.js 18+
- FastAPI backend running on `http://127.0.0.1:8000`

## Run (development)

Terminal 1 — API:

```powershell
cd c:\Users\Lenovo\Desktop\insuranceREC
.\venv\Scripts\uvicorn.exe app.main:app --reload
```

Terminal 2 — React:

```powershell
cd c:\Users\Lenovo\Desktop\insuranceREC\frontend
npm install
npm run dev
```

Open **http://localhost:5173**

Vite proxies `/api/*` to FastAPI, so no extra CORS setup is needed in dev.

## Build for production

```powershell
npm run build
npm run preview
```

Set `VITE_API_BASE` in `.env` if the API is on a different host (e.g. `https://api.example.com`).

## Stack

- React 19 + TypeScript
- Vite 6
- Tailwind CSS 4
- FastAPI backend (unchanged)

## Features ported from static HTML

- Profile form (age, cover, budget, aspect sliders)
- Demo / Developer view toggle
- Top 3 recommendations with evidence snippets
- Head-to-head (#1 vs #2)
- Policy compare table
