# Live Market-Data / Trading-Analytics Dashboard

An internal web application that ingests a live (or simulated) market feed, maintains a real-time order book and a paper trading position, computes key analytics (P&L, latency, volume, spread), caches hot data in Redis, persists history in Postgres, and streams live snapshots to a React dashboard over WebSockets.

This project is built to mirror the responsibilities in the **NK Securities Research - Software Developer (Platform/AI) Internship** job description:

- *Platform Team #1* — internal web apps for analyzing large datasets and live data streams (Quant/Infra/Ops).
- *Platform Team #2* — reliable, well-tested Python that automates trading-related processes.
- *Core* — Python (FastAPI) APIs, asynchronous programming, databases and caching, Linux/Unix.

## Architecture

```
feed (simulated | binance)
   │  trades + order books
   ▼
FeedManager ──► MetricsCalc (latency/volume) + PaperAccount (PnL)
   │                │
   │                ├─► Redis (hot order book + recent trades)   [fakeredis fallback]
   │                ├─► Postgres / SQLite (trade + snapshot history)
   │                └─► in-process subscribers (WebSocket clients)
   ▼
FastAPI (REST + /ws/stream/{symbol})
   ▼
React + TypeScript + Vite dashboard (order book, metrics, charts)
```

## Tech stack

- Backend: Python 3.12, FastAPI, uvicorn, websockets, Pydantic v2, SQLAlchemy 2.0 (async), redis + fakeredis, pytest.
- Frontend: React 18 + TypeScript + Vite, recharts.
- Ops: Dockerfile (backend), docker-compose (redis + postgres + backend + frontend), GitHub Actions CI.

## Run locally (offline, zero external services)

Defaults use an in-process `fakeredis` and a SQLite file, so nothing else is required.

```bash
# backend
cd backend
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --port 4300

# frontend (new terminal)
cd ../frontend
npm install
npm run dev
```

Open http://localhost:5173. The dashboard connects to `/ws/stream/BTCUSDT` and updates live.

## Run with real Redis + Postgres (production path)

```bash
docker compose up --build
```

This starts Redis, Postgres, the backend (port 4300) and the frontend (port 5173). Set `REDIS_URL` / `DATABASE_URL` to point the backend at your own services.

## Configuration

Copy `backend/.env.example` to `backend/.venv/.env` or export:

| Var | Default | Meaning |
|-----|---------|---------|
| `FEED` | `simulated` | `simulated` (no network) or `binance` (live public stream) |
| `SYMBOLS` | `BTCUSDT,ETHUSDT` | symbols to track |
| `BACKEND_PORT` | `4300` | HTTP/WS port (4200 is occupied on the dev machine) |
| `REDIS_URL` | empty | when set, uses real Redis; else in-process fakeredis |
| `DATABASE_URL` | empty | when set to `postgresql+asyncpg://…`, uses Postgres; else SQLite |

## API

| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/health` | status + cache backend |
| GET | `/api/symbols` | tracked symbols |
| GET | `/api/metrics/{symbol}` | latest metrics |
| GET | `/api/orderbook/{symbol}` | cached order book (from Redis) |
| GET | `/api/history/{symbol}?limit=` | persisted trades (from DB) |
| GET | `/api/trades/{symbol}?limit=` | recent trades (from Redis) |
| WS  | `/ws/stream/{symbol}` | live (book + metrics) frames |

## Tests

```bash
cd backend
pytest -q
```

All tests run offline (fakeredis + SQLite) and cover the feed, metrics math, paper P&L, REST endpoints, and the WebSocket stream.
