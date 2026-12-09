# Sensor Data Dashboard

A small full-stack data dashboard: a FastAPI backend loads a sample CSV of
(fictional) home IoT sensor readings, cleans and aggregates it with pandas,
and serves the results as JSON; a React + Vite frontend displays summary
cards, a monthly trend chart and a breakdown by room.

## What it does

- Loads `data/sensor_readings.csv` (temperature, humidity and energy readings
  from three rooms, January–June 2026).
- Cleans the data: drops rows with missing values, unparseable timestamps,
  unknown metrics and out-of-range values.
- Aggregates by month and by room/metric and exposes summary statistics.
- Frontend shows summary cards, a monthly average line chart, total energy
  use per room (bar chart) and a full breakdown table.

## Stack

- Backend: Python 3.12, FastAPI, pandas, uvicorn
- Frontend: React 18 + Vite, charts drawn with plain SVG (no chart library)
- Tests: pytest + httpx (FastAPI TestClient)
- Containers: Docker + docker-compose

## Architecture

```
data/sensor_readings.csv   # fictional sample dataset
app/
  data.py                  # load, clean, aggregate (summary / by_month / by_category)
  main.py                  # FastAPI app and endpoints
tests/
  test_app.py              # aggregation + endpoint tests
frontend/
  src/App.jsx              # dashboard UI, SVG charts, fetches /api/*
```

## API endpoints

| Endpoint          | Description                              |
| ----------------- | ---------------------------------------- |
| `GET /health`     | Health check, returns `{"status": "ok"}` |
| `GET /api/summary`    | Overall stats and per-metric aggregates |
| `GET /api/by-month`   | Monthly mean per metric               |
| `GET /api/by-category`| Aggregates per room and metric        |

## How to run (local)

```bash
# Backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload          # http://localhost:8000

# Frontend (new terminal)
cd frontend
npm install
npm run dev                            # http://localhost:5173
```

The Vite dev server proxies `/api` to `http://localhost:8000`. For a
production build, set `VITE_API_URL` to the API base URL (see `.env.example`).

## How to run (Docker)

```bash
docker compose up --build
```

This starts the API on `http://localhost:8000` and the frontend (served by
nginx) on `http://localhost:5173`. Note: the built frontend calls the API at
the same origin through `/api`, so the nginx container proxies those requests
to the API service — see `frontend/Dockerfile` and `frontend/nginx.conf`.
If you run the frontend container on its own, set `VITE_API_URL` at build
time to point at a reachable API.

## How to test

```bash
pytest -v
```

Tests cover data cleaning (invalid/missing/out-of-range rows), the
aggregation functions and all four API endpoints.

## Data

All data in `data/sensor_readings.csv` is **fictional sample data**, made up
for this project: simulated temperature (°C), humidity (%) and energy (kWh)
readings from a small home sensor network. It does not describe any real
devices, people or company. The file also contains a few intentionally dirty
rows (missing value, invalid timestamp, out-of-range value, unknown metric)
so the cleaning step has something to do.

## License

MIT — see `LICENSE`.
