from sqlalchemy import (
    Float,
    Integer,
    String,
    BigInteger,
)
from sqlalchemy.ext.asyncio import create_async_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from app.config import settings
import os

# Default SQLite file lives in backend/data/ (repo root for the app package),
# one level above app/db/.
_DB_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "..", "data")
DEFAULT_DB = "sqlite+aiosqlite:///" + os.path.join(_DB_DIR, "market.db")


class Base(DeclarativeBase):
    pass


class TradeRow(Base):
    __tablename__ = "trades"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    symbol: Mapped[str] = mapped_column(String(20), index=True)
    ts: Mapped[int] = mapped_column(BigInteger, index=True)
    price: Mapped[float] = mapped_column(Float)
    qty: Mapped[float] = mapped_column(Float)
    side: Mapped[str] = mapped_column(String(4))


class SnapshotRow(Base):
    __tablename__ = "snapshots"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    symbol: Mapped[str] = mapped_column(String(20), index=True)
    ts: Mapped[int] = mapped_column(BigInteger, index=True)
    mid: Mapped[float] = mapped_column(Float)
    bid: Mapped[float] = mapped_column(Float)
    ask: Mapped[float] = mapped_column(Float)


class OrderRow(Base):
    __tablename__ = "orders"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    symbol: Mapped[str] = mapped_column(String(20), index=True)
    ts: Mapped[int] = mapped_column(BigInteger)
    side: Mapped[str] = mapped_column(String(4))
    qty: Mapped[float] = mapped_column(Float)
    price: Mapped[float] = mapped_column(Float)


def make_engine():
    if not settings.database_url:
        os.makedirs(_DB_DIR, exist_ok=True)
    url = settings.database_url or DEFAULT_DB
    # SQLite needs check_same_thread False; postgres handles pooling natively
    connect_args = {"check_same_thread": False} if url.startswith("sqlite") else {}
    return create_async_engine(url, future=True, connect_args=connect_args)
