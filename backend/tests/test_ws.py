from starlette.testclient import TestClient

from app.main import app, manager


def test_ws_stream_receives_live_frames():
    # manager fixture is already started (see conftest). Use TestClient which
    # runs the ASGI app (and its lifespan) to open a real WebSocket.
    with TestClient(app) as client:  # triggers lifespan start/stop
        with client.websocket_connect("/ws/stream/BTCUSDT") as ws:
            msg = ws.receive_json()
            assert "book" in msg
            assert "metrics" in msg
            assert msg["book"]["symbol"] == "BTCUSDT"
            assert msg["book"]["best_ask"] > msg["book"]["best_bid"]


def test_ws_unknown_symbol_errors():
    with TestClient(app) as client:
        with client.websocket_connect("/ws/stream/NOPEUSDT") as ws:
            msg = ws.receive_json()
            assert "error" in msg
