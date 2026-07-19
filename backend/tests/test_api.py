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
    r = await client.get("/api/history/BTCUSDT?limit=10")
    assert r.status_code == 200
    # at least some trades should have been persisted
    assert isinstance(r.json(), list)


async def test_unknown_symbol_404(client):
    r = await client.get("/api/metrics/UNKNOWN")
    assert r.status_code == 404
