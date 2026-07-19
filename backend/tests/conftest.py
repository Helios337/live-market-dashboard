import asyncio
import os
import sys

# Ensure backend/ is importable and offline defaults are set BEFORE app import
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

os.environ.setdefault("FEED", "simulated")
os.environ.setdefault("SYMBOLS", "BTCUSDT,ETHUSDT")
os.environ.setdefault("REDIS_URL", "")
os.environ.setdefault("DATABASE_URL", "")
os.environ.setdefault("BACKEND_PORT", "4399")

import pytest
from httpx import ASGITransport, AsyncClient

from app.main import app, manager  # the app's global manager


@pytest.fixture
async def app_manager():
    """Start the app's global FeedManager and let it tick."""
    await manager.start(["BTCUSDT", "ETHUSDT"])
    await asyncio.sleep(0.6)  # allow several feed ticks
    yield manager
    await manager.stop()


@pytest.fixture
async def client(app_manager):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as c:
        yield c
