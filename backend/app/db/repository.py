from sqlalchemy import select

from app.db.models import SnapshotRow, TradeRow
from app.db.session import SessionLocal


async def save_trade(trade) -> None:
    async with SessionLocal() as s:
        s.add(TradeRow(symbol=trade.symbol, ts=trade.ts, price=trade.price,
                       qty=trade.qty, side=trade.side))
        await s.commit()


async def save_snapshot(symbol: str, ts: int, mid: float, bid: float, ask: float) -> None:
    async with SessionLocal() as s:
        s.add(SnapshotRow(symbol=symbol, ts=ts, mid=mid, bid=bid, ask=ask))
        await s.commit()


async def get_history(symbol: str, limit: int = 200) -> list[TradeRow]:
    async with SessionLocal() as s:
        res = await s.execute(
            select(TradeRow).where(TradeRow.symbol == symbol)
            .order_by(TradeRow.ts.desc()).limit(limit)
        )
        rows = res.scalars().all()
        return list(reversed(rows))  # chronological


async def get_snapshots(symbol: str, limit: int = 500) -> list[SnapshotRow]:
    async with SessionLocal() as s:
        res = await s.execute(
            select(SnapshotRow).where(SnapshotRow.symbol == symbol)
            .order_by(SnapshotRow.ts.desc()).limit(limit)
        )
        rows = res.scalars().all()
        return list(reversed(rows))
