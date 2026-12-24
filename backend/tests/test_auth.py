import pytest
from starlette.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

from app.main import app
from app.config import settings

SECRET = "test-secret-key"


@pytest.fixture
def keyed(monkeypatch):
    monkeypatch.setattr(settings, "api_key", SECRET)
    return SECRET


async def test_health_stays_public(client):
    r = await client.get("/api/health")
    assert r.status_code == 200


async def test_protected_open_when_no_key_configured(client):
    # default offline mode: API_KEY empty -> everything allowed
    assert not settings.api_key
    r = await client.get("/api/symbols")
    assert r.status_code == 200


async def test_missing_key_rejected(client, keyed):
    r = await client.get("/api/symbols")
    assert r.status_code == 401


@pytest.mark.parametrize("key", [b"nope", "schl\u00fcssel".encode("latin-1")])
async def test_wrong_key_rejected(client, keyed, key):
    r = await client.get("/api/symbols", headers={b"X-API-Key": key})
    assert r.status_code == 401


async def test_orders_need_the_key(client, keyed):
    r = await client.post("/api/orders", json={"symbol": "BTCUSDT", "side": "buy", "qty": 1})
    assert r.status_code == 401


async def test_correct_key_accepted(client, keyed):
    r = await client.get("/api/symbols", headers={"X-API-Key": SECRET})
    assert r.status_code == 200


async def test_health_public_even_with_key(client, keyed):
    # load balancers / container healthcheck must keep working
    r = await client.get("/api/health")
    assert r.status_code == 200


def test_ws_rejected_without_key(keyed):
    with TestClient(app) as c:
        with pytest.raises(WebSocketDisconnect):
            with c.websocket_connect("/ws/stream/BTCUSDT"):
                pass


def test_ws_accepts_key_query_param(keyed):
    with TestClient(app) as c:
        with c.websocket_connect(f"/ws/stream/BTCUSDT?key={SECRET}") as ws:
            msg = ws.receive_json()
            assert "book" in msg


def test_ws_open_when_no_key_configured():
    assert not settings.api_key
    with TestClient(app) as c:
        with c.websocket_connect("/ws/stream/BTCUSDT") as ws:
            msg = ws.receive_json()
            assert "book" in msg
