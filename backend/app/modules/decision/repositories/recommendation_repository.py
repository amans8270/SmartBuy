"""Recommendation repository."""

from uuid import UUID

from sqlalchemy import select

from backend.app.core.database.manager import DatabaseManager
from backend.app.core.database.models import TradeRecommendationRecord
from backend.app.modules.decision.domain.entities import TradeRecommendation


def _recommendation_from_record(rec: TradeRecommendationRecord) -> TradeRecommendation:
    return TradeRecommendation(
        recommendation_id=rec.recommendation_id,
        correlation_id=rec.correlation_id,
        action=rec.action,  # type: ignore[arg-type]
        symbol=rec.symbol,
        option_type=rec.option_type,  # type: ignore[arg-type]
        strike_price=rec.strike_price,
        entry_price=rec.entry_price,
        stop_loss=rec.stop_loss,
        target_1=rec.target_1,
        target_2=rec.target_2,
        quantity=rec.quantity,
        probability_score=rec.probability_score,
        confidence_score=rec.confidence_score,
        risk_reward_ratio=rec.risk_reward_ratio,
        reasoning=rec.reasoning,
        key_factors=rec.key_factors,
        created_at=rec.created_at,
    )


class RecommendationRepository:
    """Persistence boundary for trade recommendations."""

    def __init__(self, database_manager: DatabaseManager) -> None:
        self._database_manager = database_manager

    async def save(self, rec: TradeRecommendation) -> None:
        """Persist a trade recommendation."""

        async with self._database_manager.session() as session:
            record = TradeRecommendationRecord(
                recommendation_id=rec.recommendation_id,
                correlation_id=rec.correlation_id,
                action=rec.action,
                symbol=rec.symbol,
                option_type=rec.option_type,
                strike_price=rec.strike_price,
                entry_price=rec.entry_price,
                stop_loss=rec.stop_loss,
                target_1=rec.target_1,
                target_2=rec.target_2,
                quantity=rec.quantity,
                probability_score=rec.probability_score,
                confidence_score=rec.confidence_score,
                risk_reward_ratio=rec.risk_reward_ratio,
                reasoning=rec.reasoning,
                key_factors=rec.key_factors,
                created_at=rec.created_at,
            )
            session.add(record)
            await session.commit()

    async def get(self, correlation_id: UUID) -> TradeRecommendation | None:
        """Retrieve the latest trade recommendation for a correlation ID."""

        async with self._database_manager.session() as session:
            result = await session.execute(
                select(TradeRecommendationRecord)
                .where(TradeRecommendationRecord.correlation_id == correlation_id)
                .order_by(TradeRecommendationRecord.created_at.desc())
                .limit(1)
            )
            record = result.scalar_one_or_none()
            return _recommendation_from_record(record) if record else None
