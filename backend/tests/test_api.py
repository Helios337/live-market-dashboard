async def test_health(client):
    r = await client.get("/api/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


async def test_symbols(client):
    r = await client.get("/api/symbols")
    assert r.status_code == 200
    syms = r.json()["symbols"]
    assert "BTCUSDT" in syms


async def test_metrics_present(client):
    r = await client.get("/api/metrics/BTCUSDT")
    assert r.status_code == 200
    data = r.json()
    assert data["symbol"] == "BTCUSDT"
    assert data["mid"] is not None


async def test_orderbook_cached(client):
    r = await client.get("/api/orderbook/BTCUSDT")
    assert r.status_code == 200
    b = r.json()
    assert len(b["bids"]) >= 10
    assert b["best_ask"] > b["best_bid"]


async def test_history_returns_rows(client):
    r = await client.get("/api/history/BTCUSDT?limit=3")
    assert r.status_code == 200
    rows = r.json()
    assert len(rows) == 3
    assert [t["ts"] for t in rows] == sorted(t["ts"] for t in rows)


async def test_snapshots_once_per_second(client):
    r = await client.get("/api/snapshots/ETHUSDT")
    assert r.status_code == 200
    rows = r.json()
    assert rows and rows[-1]["bid"] < rows[-1]["mid"] < rows[-1]["ask"]
    # one per second and restart, although the book changes ten times a second
    assert all(b["ts"] - a["ts"] >= 500 for a, b in zip(rows, rows[1:]))


async def test_health_names_symbols_without_prices(client, app_manager):
    book = app_manager.states["ETHUSDT"].book
    app_manager.states["ETHUSDT"]._task.cancel()
    app_manager.states["ETHUSDT"].book = book.model_copy(update={"ts": book.ts - 60_000})
    r = await client.get("/api/health")
    assert (r.status_code, r.json()["status"], r.json()["stale_symbols"]) == (200, "degraded", ["ETHUSDT"])


async def test_unknown_symbol_404(client):
    r = await client.get("/api/metrics/UNKNOWN")
    assert r.status_code == 404
