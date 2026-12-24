from sqlalchemy import insert, select

from app.db.models import OrderRow, SnapshotRow, TradeRow
from app.db.session import SessionLocal
from app.schemas import Order, Snapshot, Trade


async def save(rows: list[Trade | Snapshot]) -> None:
    """Stores a batch in one transaction."""
    if not rows:
        return
    async with SessionLocal() as s:
        for schema, table in ((Trade, TradeRow), (Snapshot, SnapshotRow)):
            values = [r.model_dump() for r in rows if isinstance(r, schema)]
            if values:
                await s.execute(insert(table), values)
        await s.commit()


async def save_order(order: Order) -> None:
    async with SessionLocal() as s:
        await s.execute(insert(OrderRow), [order.model_dump()])
        await s.commit()


async def _latest(table, symbol: str, limit: int | None) -> list:
    """The newest rows of a symbol, oldest first. By id, not by time: several
    trades often share the same millisecond."""
    async with SessionLocal() as s:
        res = await s.execute(
            select(table).where(table.symbol == symbol)
            .order_by(table.id.desc()).limit(limit)
        )
        return list(reversed(res.scalars().all()))


async def get_history(symbol: str, limit: int) -> list[TradeRow]:
    return await _latest(TradeRow, symbol, limit)


async def get_snapshots(symbol: str, limit: int) -> list[SnapshotRow]:
    return await _latest(SnapshotRow, symbol, limit)


async def get_orders(symbol: str, limit: int | None = None) -> list[OrderRow]:
    return await _latest(OrderRow, symbol, limit)
