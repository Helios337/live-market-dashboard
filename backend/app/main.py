import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import routes, ws
from app.config import settings
from app.state import manager

# uvicorn configures its own loggers but not the root handler, so app-level
# loggers (feed manager, binance feed) would be lost without this.
logging.basicConfig(level=logging.INFO)


@asynccontextmanager
async def lifespan(app: FastAPI):
    await manager.start(settings.symbol_list)
    yield
    await manager.stop()


app = FastAPI(title="Live Market Dashboard", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(routes.router)
app.include_router(routes.protected)
app.include_router(ws.router)
