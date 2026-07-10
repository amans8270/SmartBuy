"""Replay Manager Service."""

import asyncio
from datetime import UTC, datetime
from uuid import uuid4
import structlog
from sqlalchemy import select
from backend.app.core.database.manager import DatabaseManager
from backend.app.core.database.models import TickRecord
from backend.app.modules.market_data.domain.entities import Tick
from backend.app.modules.market_data.publishers.market_publisher import MarketPublisher
from backend.app.modules.market_data.exceptions import ReplayException
from backend.app.shared.events.market import TickReceived

logger = structlog.get_logger(__name__)


class ReplayManager:
    """Replays historical sessions by querying ticks and emitting them with speed factor delays."""

    def __init__(self, database_manager: DatabaseManager, publisher: MarketPublisher) -> None:
        self._db = database_manager
        self._publisher = publisher
        self._active_replays: dict[str, bool] = {}

    async def start_replay(
        self,
        session_id: str,
        symbol: str,
        start_time: datetime,
        end_time: datetime,
        speed_factor: float = 1.0,
    ) -> None:
        """Fetch historical ticks and stream them back to simulate active feeds."""
        if session_id in self._active_replays:
            raise ReplayException(f"Replay session {session_id} is already active.")
        if speed_factor <= 0:
            raise ReplayException("Replay speed factor must be greater than zero.")

        self._active_replays[session_id] = True
        logger.info("replay_session_started", session_id=session_id, symbol=symbol, speed=speed_factor)
        await self._publisher.publish_replay_started(session_id, start_time)

        try:
            # 1. Fetch ticks from DB between start_time and end_time
            async with self._db.session() as session:
                stmt = (
                    select(TickRecord)
                    .where(
                        TickRecord.symbol == symbol.upper(),
                        TickRecord.timestamp >= start_time,
                        TickRecord.timestamp <= end_time,
                    )
                    .order_by(TickRecord.timestamp.asc())
                )
                res = await session.execute(stmt)
                records = res.scalars().all()

            if not records:
                logger.warn("replay_no_data_found", session_id=session_id, symbol=symbol)
                await self._publisher.publish_replay_finished(session_id, datetime.now(UTC))
                self._active_replays.pop(session_id, None)
                return

            logger.info("replay_data_loaded", session_id=session_id, count=len(records))

            # 2. Iterate ticks and delay by timestamp diff
            last_ts = records[0].timestamp
            for rec in records:
                if not self._active_replays.get(session_id, False):
                    logger.info("replay_cancelled_mid_session", session_id=session_id)
                    break

                diff = (rec.timestamp - last_ts).total_seconds()
                if diff > 0:
                    delay = diff / speed_factor
                    # Cap delay at 5 seconds during fast replay to keep stream moving
                    await asyncio.sleep(min(delay, 5.0))

                last_ts = rec.timestamp

                # Broadcast tick feed event (as if received live)
                tick_received = TickReceived(
                    correlation_id=uuid4(),
                    symbol=rec.symbol,
                    price=rec.price,
                    volume=rec.volume,
                    timestamp_ns=int(rec.timestamp.timestamp() * 1e9),
                )
                await self._publisher._publisher.publish(tick_received)

            await self._publisher.publish_replay_finished(session_id, datetime.now(UTC))

        except Exception as ex:
            logger.error("replay_execution_failed", session_id=session_id, error=str(ex))
            raise ReplayException(f"Replay execution failed: {ex}") from ex
        finally:
            self._active_replays.pop(session_id, None)

    async def stop_replay(self, session_id: str) -> None:
        """Halt an active replay session."""
        if session_id in self._active_replays:
            self._active_replays[session_id] = False
            logger.info("replay_session_stop_requested", session_id=session_id)
        else:
            raise ReplayException(f"Replay session {session_id} is not active.")
