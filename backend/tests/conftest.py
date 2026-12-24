import asyncio
import os
import sys
import tempfile

# Ensure backend/ is importable and offline defaults are set BEFORE app import
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

# Set, not only defaulted: tests must never write into a real database or cache.
os.environ.update(
    FEED="simulated",
    SYMBOLS="BTCUSDT,ETHUSDT",
    REDIS_URL="",
    DATABASE_URL=f"sqlite+aiosqlite:///{tempfile.mkdtemp()}/test.db",
    API_KEY="",
)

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
