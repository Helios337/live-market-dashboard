# Live Market-Data / Trading-Analytics Dashboard

An internal web application that ingests a live (or simulated) market feed, maintains a real-time order book, lets you place paper orders against it, computes key analytics (P&L, latency, volume, spread), caches hot data in Redis, persists history in Postgres, and streams live snapshots to a React dashboard over WebSockets.

The project mirrors the responsibilities of a Platform/Core engineering role: internal web apps for live data streams, reliable asynchronous Python for trading-adjacent processes, FastAPI services, databases and caching, and containerized deployment.

## Features

- Pluggable market feed: deterministic offline simulator or live Binance public stream with automatic reconnect and backoff.
- Real-time order book (20 levels per side) with depth visualization.
- Rolling analytics: bid/ask spread, mid price, 10-second volume window, and trade latency (avg/p95), measured from each trade's own time stamp until it is processed here.
- Paper trading: buy, sell or close a position from the dashboard.
  Orders fill at once against the live order book, level by level, so a large order gets a worse price.
  The account keeps position, weighted entry, realized and unrealized PnL, including position flips, and survives a restart.
- Redis-backed hot cache for books and recent trades, with an in-process fakeredis fallback so the app runs with zero external services.
- Postgres (or SQLite) trade and snapshot history via async SQLAlchemy.
- WebSocket streaming with per-subscriber backpressure: a slow client misses the oldest frames and never stalls the feed.
- Prices keep flowing while Redis or the database is down; what they missed is written once they are back.
- The page says so when prices are old or the connection is gone, instead of showing them as live.
- Optional shared-secret API auth, health checks, and a production nginx deployment.

## Architecture

```mermaid
flowchart TD
    feed["Feed<br/>simulated or Binance"] --> manager["FeedManager"]
    manager --> metrics["Latency, volume and paper profit"]
    manager --> writer["Batch writers"]
    writer --> redis[("Redis<br/>hot order book, fakeredis fallback")]
    writer --> sql[("Postgres or SQLite<br/>trades, prices, orders")]
    manager --> subs["WebSocket subscribers"]
    metrics --> api["FastAPI<br/>REST and /ws/stream"]
    redis --> api
    sql --> api
    subs --> api
    api --> ui["React dashboard<br/>order book, metrics, charts"]
    ui -->|"paper orders"| api
```

Each symbol runs an independent feed task.
Every tick updates the book and the metrics in memory and fans out a JSON snapshot to WebSocket subscribers.
Fanout never blocks: a subscriber that cannot keep up misses its oldest frames (counted in `dropped_frames`) while everyone else keeps streaming.

Redis and the database are written four times a second, in batches and beside the feed.
A slow or unreachable store therefore delays history, never prices.
Up to 50,000 trades wait in memory during an outage; beyond that the oldest are given up.

A paper order is stored before it changes the account, and stored orders are replayed at startup.
It is refused when the last order book is older than five seconds or holds less than the wanted amount.

## Tech stack

- Backend: Python 3.12, FastAPI, uvicorn, websockets, Pydantic v2, SQLAlchemy 2.0 (async), redis + fakeredis, pytest.
- Frontend: React 18 + TypeScript + Vite, recharts.
- Ops: multi-stage Dockerfiles (backend runs non-root uvicorn, frontend serves a static build through nginx), docker-compose with healthchecks, GitHub Actions CI (backend pytest + frontend typecheck/build).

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

Compose starts Redis and Postgres with healthchecks, then the backend, then the frontend nginx container on port 5173. The frontend serves the built static bundle and same-origin-proxies `/api` and `/ws` to the backend, so the browser never talks to the backend directly. To use your own Redis or Postgres instead, set `REDIS_URL` / `DATABASE_URL`.

## Configuration

Copy `backend/.env.example` to `backend/.env` or export these variables:

| Var | Default | Meaning |
|-----|---------|---------|
| `FEED` | `simulated` | `simulated` (no network) or `binance` (live public stream) |
| `SYMBOLS` | `BTCUSDT,ETHUSDT` | symbols to track (max 20, uppercase alphanumeric, deduplicated) |
| `BACKEND_PORT` | `4300` | HTTP/WS port (4200 is occupied on the dev machine) |
| `REDIS_URL` | empty | when set, uses real Redis; else in-process fakeredis |
| `DATABASE_URL` | empty | when set to `postgresql+asyncpg://...`, uses Postgres; else SQLite |
| `API_KEY` | empty | optional shared-secret auth (see below) |
| `VITE_BACKEND_URL` | `http://localhost:4300` | dev proxy target for the frontend Vite server |
| `VITE_API_KEY` | empty | dev-only: lets `npm run dev` talk to a keyed backend |

Symbols are validated at startup and the app fails fast with a clear error on invalid configuration, rather than opening connections to garbage stream names.

### Auth (optional)

The dashboard is an internal tool, so auth is opt-in and deliberately simple. Leave `API_KEY` empty to run fully open (the offline/dev default). When set:

- `/api/health` stays public so load balancers and container healthchecks keep working.
- Every other `/api` route requires the `X-API-Key` header.
- `/ws/stream/{symbol}` requires the key as `?key=<API_KEY>` (or the header).
- Keys are compared in constant time.

In the docker deployment, run `API_KEY=secret docker compose up`. The nginx template injects the header into proxied requests, so the browser never sees the secret and no frontend rebuild is needed. For `npm run dev` against a keyed backend, use `VITE_API_KEY=secret npm run dev`.

## API

| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/health` | `ok`, or `degraded` with the symbols that get no prices; cache backend (always public) |
| GET | `/api/symbols` | tracked symbols |
| GET | `/api/metrics/{symbol}` | latest metrics |
| GET | `/api/orderbook/{symbol}` | cached order book (from Redis) |
| GET | `/api/history/{symbol}?limit=` | persisted trades (from DB) |
| GET | `/api/snapshots/{symbol}?limit=` | persisted prices, one per second (from DB) |
| GET | `/api/trades/{symbol}?limit=` | recent trades (from Redis) |
| GET | `/api/orders/{symbol}?limit=` | your paper orders (from DB) |
| POST | `/api/orders` | place a paper order at the market price: `{"symbol": "BTCUSDT", "side": "buy", "qty": 0.5}` |
| WS  | `/ws/stream/{symbol}` | live (book + metrics) frames; the first one also carries the last five minutes for the charts |

`limit` query params are clamped server-side, so a client cannot read the whole table in one request.

## Project structure

```
backend/
  app/
    api/          REST + WS routes, auth dependency
    cache/        Redis / fakeredis cache
    db/           SQLAlchemy models, engine, repository
    feed/         feed abstraction, simulated + Binance feeds, manager
    services/     metrics math, paper trading account, batch writer
    config.py     typed settings (pydantic-settings)
    schemas.py    Pydantic wire models
    state.py      shared singletons (FeedManager)
  tests/          offline pytest suite
frontend/
  src/
    api.ts        WS client + REST helpers
    useMarket.ts  connection, symbol and chart state
    components/   order book, metrics bar, charts, order ticket
  nginx.conf.template   prod reverse proxy config (envsubst-rendered)
docker-compose.yml
.github/workflows/ci.yml
```

## Tests

```bash
cd backend
pip install -r requirements-dev.txt
pytest -q
```

All tests run offline (fakeredis and a temporary SQLite file).
They cover the feed, metrics math, paper orders and P&L including position flips, REST endpoints, the WebSocket stream, fanout backpressure, storage outages, symbol validation, and API-key auth.

```bash
cd frontend
npm test
```

The frontend tests cover the connection (other symbols, a late or silent server), price formatting, the charts' data and the order ticket.
CI also typechecks and builds it via `npm run build` (`tsc && vite build`).
