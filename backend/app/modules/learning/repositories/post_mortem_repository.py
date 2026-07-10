"""Post-mortem analysis repository."""

from uuid import UUID
from sqlalchemy import select
from backend.app.core.database.manager import DatabaseManager
from backend.app.core.database.models import PostMortemRecord
from backend.app.modules.learning.domain.entities import PostMortem


def _post_mortem_from_record(rec: PostMortemRecord) -> PostMortem:
    return PostMortem(
        post_mortem_id=rec.post_mortem_id,
        position_id=rec.position_id,
        correlation_id=rec.correlation_id,
        outcome=rec.outcome,
        analysis_text=rec.analysis_text,
        failure_reasons=rec.failure_reasons,
        indicator_snapshot=rec.indicator_snapshot,
        research_bias=rec.research_bias,
        trade_direction=rec.trade_direction,
        entry_price=rec.entry_price,
        exit_price=rec.exit_price,
        pnl=rec.pnl,
    )


class PostMortemRepository:
    """Persistence boundary for trade post-mortems."""

    def __init__(self, database_manager: DatabaseManager) -> None:
        self._database_manager = database_manager

    async def save(self, post_mortem: PostMortem) -> None:
        """Persist a post-mortem analysis."""
        async with self._database_manager.session() as session:
            record = PostMortemRecord(
                post_mortem_id=post_mortem.post_mortem_id,
                position_id=post_mortem.position_id,
                correlation_id=post_mortem.correlation_id,
                outcome=post_mortem.outcome,
                analysis_text=post_mortem.analysis_text,
                failure_reasons=post_mortem.failure_reasons,
                indicator_snapshot=post_mortem.indicator_snapshot,
                research_bias=post_mortem.research_bias,
                trade_direction=post_mortem.trade_direction,
                entry_price=post_mortem.entry_price,
                exit_price=post_mortem.exit_price,
                pnl=post_mortem.pnl,
            )
            session.add(record)
            await session.commit()

    async def get(self, position_id: UUID) -> PostMortem | None:
        """Retrieve a post-mortem record by position ID."""
        async with self._database_manager.session() as session:
            result = await session.execute(
                select(PostMortemRecord)
                .where(PostMortemRecord.position_id == position_id)
                .limit(1)
            )
            record = result.scalar_one_or_none()
            return _post_mortem_from_record(record) if record else None
