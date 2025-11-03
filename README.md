# AlphaSeeker

Minimal options strategy lab with:
- Backend: FastAPI (Python 3.12)
- Frontend: Vue 3 + Vite (Pinia, Router, Chart.js)
- Tooling: Docker Compose, pre-commit (ruff + black)

## Quickstart (local dev)

1) Copy environment file

```bash
cp .env.example .env
```

2) Backend (Python venv + FastAPI)

```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r backend/requirements.txt
cd backend && uvicorn app.main:app --reload
```

API: http://localhost:8000 (docs at /docs, redoc at /redoc)
  - Health: /health, IB Health: /health/ib

3) Frontend (Vite dev server)

```bash
cd frontend
npm install
npm run dev
```

Web: http://localhost:5173

Alternatively using Docker (hot reload):

```bash
docker compose up --build
```

## Repo Structure

```
backend/       # FastAPI app, Python 3.12
frontend/      # Vue 3 + Vite app
```

## Polygon setup

1) Create an account at polygon.io and obtain your API key.
2) Add to `.env`:

```
POLYGON_API_KEY=your_real_key_here
DATA_SOURCE=polygon
# Optional Redis cache for Polygon
POLYGON_REDIS_URL=redis://localhost:6379/0
```
3) Start the backend and verify:
   - `GET /market/underlying?symbol=AAPL`
   - `GET /market/chain?symbol=AAPL&expiry=2025-11-07`

## Development Notes

- Backend runs with `uvicorn --reload`
- Frontend runs with Vite dev server
- Both services are volume-mounted for hot reload

## Pre-commit Hooks

Install and enable hooks (requires Python 3.12 and pre-commit installed locally):

```bash
pipx install pre-commit || pip install pre-commit
pre-commit install
```

Run on demand:

```bash
pre-commit run --all-files
```

## Environment

`.env.example` contains Polygon and legacy IB settings. Copy it to `.env` and adjust as needed.

## Curl examples

```bash
# Health
curl -s http://localhost:8000/health | jq .

# Underlying
curl -s "http://localhost:8000/market/underlying?symbol=AAPL" | jq .

# Option quote
curl -s "http://localhost:8000/market/option-quote?symbol=AAPL&expiry=20251219&strike=100&right=C" | jq .

# Option chain (calls)
curl -s "http://localhost:8000/market/chain?symbol=AAPL&expiry=20251219&right=C" | jq .

# Strategy compare
curl -s -H "Content-Type: application/json" -X POST \
  -d '{
  "symbol":"QBTS","expiry":"20251107",
  "priceMin":15,"priceMax":60,"priceStep":0.5,
  "strategyA":{"qtyLong":1,"kHigh":45,"qtyShort":1,"kLow":35,"premLong":null,"premShort":null},
  "strategyB":{"qtyShort":1,"kLow":40,"qtyLong":1,"kHigh":45,"premShort":null,"premLong":null},
  "strategyC":{"sharesShort":200,"shortEntry":35.04,"qtyCalls":2,"kCall":45,"premCall":null}
}' http://localhost:8000/strategies/compare | jq .
```

See ready-made scripts in `requests/`.

## Screenshots

![Dashboard](docs/screenshots/dashboard.png)

![Compare](docs/screenshots/compare.png)

## Troubleshooting

- Ports in use: API 8000, Web 5173. Stop other services or change ports.
- IB not connected: start TWS/Gateway, check `IB_PORT` in `.env`, then retry `/health/ib`.
- SSL errors: Dev uses HTTP; if behind a proxy, ensure it forwards correctly.
- macOS prompts: Approve network access when first running backend/frontend.



