"""Persistence service repository for writing indicators and quality metrics."""

from datetime import datetime, UTC
from uuid import uuid4
import structlog
from sqlalchemy.ext.asyncio import AsyncSession
from backend.app.core.database.manager import DatabaseManager
from backend.app.core.database.models import (
    IndicatorValueRecord,
    IndicatorVersionRecord,
    MarketQualityRecord,
    OptionIndicatorRecord,
    GreeksRecord,
    IndicatorEventRecord,
)
from backend.app.modules.indicator_engine.schemas.entities import (
    IndicatorValue,
    OptionIndicators,
    GreeksData,
    MarketQuality,
)

logger = structlog.get_logger(__name__)


class PersistenceService:
    """SQLAlchemy Repository layer for technical and quantitative options indicators."""

    def __init__(self, db_manager: DatabaseManager) -> None:
        self._db = db_manager

    async def save_indicator_value(self, value: IndicatorValue, version: str) -> None:
        """Save a single indicator value to the database."""
        async with self._db.session() as session:  # type: AsyncSession
            record = IndicatorValueRecord(
                indicator_value_id=uuid4(),
                symbol=value.symbol,
                timeframe=value.timeframe,
                timestamp=value.timestamp,
                indicator_name=value.name,
                value=value.value,
                version=version,
                metadata_=value.metadata,
                created_at=datetime.now(UTC),
            )
            session.add(record)
            await session.commit()

    async def save_market_quality(self, mq: MarketQuality) -> None:
        """Save market quality score details to the database."""
        async with self._db.session() as session:
            record = MarketQualityRecord(
                quality_id=uuid4(),
                symbol=mq.symbol,
                timeframe=mq.timeframe,
                timestamp=mq.timestamp,
                trend_strength=mq.trend_strength,
                momentum_strength=mq.momentum_strength,
                volatility_score=mq.volatility_score,
                liquidity_score=mq.liquidity_score,
                participation_score=mq.participation_score,
                market_quality_score=mq.market_quality_score,
                created_at=datetime.now(UTC),
            )
            session.add(record)
            await session.commit()

    async def save_option_indicators(self, opt: OptionIndicators) -> None:
        """Save put-call ratios, open interest changes, and pain points."""
        async with self._db.session() as session:
            record = OptionIndicatorRecord(
                option_indicator_id=uuid4(),
                symbol=opt.symbol,
                timestamp=opt.timestamp,
                pcr=opt.pcr,
                oi_change=opt.oi_change,
                max_pain=opt.max_pain,
                call_writing=opt.call_writing,
                put_writing=opt.put_writing,
                iv_rank=opt.iv_rank,
                iv_percentile=opt.iv_percentile,
                oi_build_up=opt.oi_build_up,
                created_at=datetime.now(UTC),
            )
            session.add(record)
            await session.commit()

    async def save_greeks(self, greeks: list[GreeksData]) -> None:
        """Save call/put delta, gamma, vega, theta, and rho details."""
        async with self._db.session() as session:
            for gk in greeks:
                record = GreeksRecord(
                    greek_id=uuid4(),
                    symbol=gk.symbol,
                    timestamp=gk.timestamp,
                    strike_price=gk.strike_price,
                    option_type=gk.option_type,
                    delta=gk.delta,
                    gamma=gk.gamma,
                    theta=gk.theta,
                    vega=gk.vega,
                    rho=gk.rho,
                    created_at=datetime.now(UTC),
                )
                session.add(record)
            await session.commit()

    async def save_indicator_version(self, name: str, version: str, dependencies: list[str]) -> None:
        """Record versioning status for an indicator registry module."""
        async with self._db.session() as session:
            record = IndicatorVersionRecord(
                version_id=uuid4(),
                indicator_name=name,
                version=version,
                dependencies=dependencies,
                registered_at=datetime.now(UTC),
            )
            session.add(record)
            await session.commit()

    async def log_indicator_event(
        self, event_name: str, symbol: str, timeframe: str, timestamp: datetime, payload: dict
    ) -> None:
        """Log an audit entry for calculations."""
        async with self._db.session() as session:
            record = IndicatorEventRecord(
                event_id=uuid4(),
                event_name=event_name,
                symbol=symbol,
                timeframe=timeframe,
                timestamp=timestamp,
                payload=payload,
                created_at=datetime.now(UTC),
            )
            session.add(record)
            await session.commit()
