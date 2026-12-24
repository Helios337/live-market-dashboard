import asyncio
import logging
from collections import deque
from typing import Any, Awaitable, Callable

logger = logging.getLogger(__name__)


class BatchWriter:
    """Hands rows to `write` in batches, from a task of its own. A slow or
    unreachable store therefore delays history, never prices. Rows wait until
    the store accepts them; past `max_waiting` the oldest are given up."""

    INTERVAL_S = 0.25
    STOP_TIMEOUT_S = 5.0

    def __init__(self, name: str, write: Callable[[list[Any]], Awaitable[None]],
                 max_waiting: int = 50_000) -> None:
        self._name = name
        self._write = write
        self._waiting: deque = deque(maxlen=max_waiting)
        self._failing = False
        self._stopping: asyncio.Event
        self._task: asyncio.Task | None = None

    def add(self, row: Any) -> None:
        self._waiting.append(row)

    def start(self) -> None:
        self._stopping = asyncio.Event()
        self._task = asyncio.create_task(self._run())

    async def stop(self) -> None:
        """Writes what is left, unless the store is down."""
        if self._task:
            self._stopping.set()
            await asyncio.wait([self._task], timeout=self.STOP_TIMEOUT_S)
            self._task.cancel()

    async def _run(self) -> None:
        stopping = False
        while not stopping:
            try:
                stopping = await asyncio.wait_for(self._stopping.wait(), self.INTERVAL_S)
            except TimeoutError:
                pass
            await self.flush()  # once more after the signal to stop

    async def flush(self) -> None:
        batch = list(self._waiting)
        self._waiting.clear()
        try:
            await self._write(batch)
        except Exception:
            # Back in front of the rows that arrived meanwhile, for the next try.
            batch.extend(self._waiting)
            self._waiting.clear()
            self._waiting.extend(batch)
            if not self._failing:
                logger.exception("%s is not accepting data, retrying", self._name)
            self._failing = True
        else:
            if self._failing:
                logger.info("%s accepts data again", self._name)
            self._failing = False
