"""Market session service."""

from datetime import date, datetime, time, timezone
import zoneinfo
from uuid import uuid4
import structlog
from sqlalchemy import select

from backend.app.core.database.manager import DatabaseManager
from backend.app.core.database.models import MarketSessionRecord
from backend.app.core.events.publisher import EventPublisher
from backend.app.modules.market_data.domain.entities import MarketSessionData
from backend.app.modules.market_data.domain.enums import MarketStatus
from backend.app.shared.events.market import MarketClosed, MarketOpened

logger = structlog.get_logger(__name__)


class MarketSessionService:
    """Manages trading sessions and validates entry windows."""

    def __init__(
        self,
        database_manager: DatabaseManager,
        event_publisher: EventPublisher,
    ) -> None:
        self._database_manager = database_manager
        self._event_publisher = event_publisher
        self._current_status = MarketStatus.CLOSED

    @property
    def current_status(self) -> MarketStatus:
        """Return the current session status."""
        return self._current_status

    async def open_market(self, session_date: date, open_time: datetime) -> None:
        """Open the market session for the given date."""
        if open_time.tzinfo is None:
            open_time = open_time.replace(tzinfo=timezone.utc)
        else:
            open_time = open_time.astimezone(timezone.utc)

        self._current_status = MarketStatus.OPEN

        async with self._database_manager.session() as session:
            record = await session.get(MarketSessionRecord, session_date)
            if record:
                record.status = MarketStatus.OPEN
                record.open_time = open_time
            else:
                session.add(
                    MarketSessionRecord(
                        session_date=session_date,
                        status=MarketStatus.OPEN,
                        open_time=open_time,
                    )
                )
            await session.commit()

        # Publish event
        event = MarketOpened(
            correlation_id=uuid4(),
            market="NSE",
            session_date=session_date.isoformat(),
            open_timestamp=open_time.isoformat(),
        )
        await self._event_publisher.publish(event)
        logger.info(
            "market_session_opened",
            date=session_date.isoformat(),
            open_time=open_time.isoformat(),
        )

    async def close_market(self, session_date: date, close_time: datetime) -> None:
        """Close the market session for the given date."""
        if close_time.tzinfo is None:
            close_time = close_time.replace(tzinfo=timezone.utc)
        else:
            close_time = close_time.astimezone(timezone.utc)

        self._current_status = MarketStatus.CLOSED

        async with self._database_manager.session() as session:
            record = await session.get(MarketSessionRecord, session_date)
            if record:
                record.status = MarketStatus.CLOSED
                record.close_time = close_time
            else:
                session.add(
                    MarketSessionRecord(
                        session_date=session_date,
                        status=MarketStatus.CLOSED,
                        close_time=close_time,
                    )
                )
            await session.commit()

        # Publish event
        event = MarketClosed(
            correlation_id=uuid4(),
            market="NSE",
            session_date=session_date.isoformat(),
            close_timestamp=close_time.isoformat(),
        )
        await self._event_publisher.publish(event)
        logger.info(
            "market_session_closed",
            date=session_date.isoformat(),
            close_time=close_time.isoformat(),
        )

    async def get_session(self, session_date: date) -> MarketSessionData | None:
        """Fetch the session data for a specific date from PostgreSQL."""
        async with self._database_manager.session() as session:
            record = await session.get(MarketSessionRecord, session_date)
            if record:
                return MarketSessionData(
                    session_date=record.session_date,
                    status=MarketStatus(record.status),
                    open_time=record.open_time,
                    close_time=record.close_time,
                )
            return None

    async def get_latest_session(self) -> MarketSessionData | None:
        """Fetch the most recent session from the database."""
        async with self._database_manager.session() as session:
            result = await session.execute(
                select(MarketSessionRecord)
                .order_by(MarketSessionRecord.session_date.desc())
                .limit(1)
            )
            record = result.scalar_one_or_none()
            if record:
                return MarketSessionData(
                    session_date=record.session_date,
                    status=MarketStatus(record.status),
                    open_time=record.open_time,
                    close_time=record.close_time,
                )
            return None

    def validate_trading_window(self, dt: datetime) -> bool:
        """Validate if the current timestamp falls in the approved Constitution windows."""
        # Convert to Asia/Kolkata (IST)
        ist_tz = zoneinfo.ZoneInfo("Asia/Kolkata")
        ist_dt = dt.astimezone(ist_tz)
        t = ist_dt.time()

        # Check the constitution rules:
        # Rule 7 windows: 09:25-10:00, 12:30-13:30, or 14:50-15:15 IST.
        windows = [
            (time(9, 25), time(10, 0)),
            (time(12, 30), time(13, 30)),
            (time(14, 50), time(15, 15)),
        ]
        for start, end in windows:
            if start <= t <= end:
                return True
        return False
