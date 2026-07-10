"""TradeMemory for retrieving historical options trade outcomes."""

import structlog
from sqlalchemy import select
from backend.app.core.database.manager import DatabaseManager
from backend.app.core.database.models import PositionRecord

logger = structlog.get_logger(__name__)


class TradeMemory:
    """Queries historical trade outcomes to provide context on past performance of similar setups."""

    def __init__(self, database_manager: DatabaseManager) -> None:
        self._database_manager = database_manager

    async def get_similar_trades_summary(self, symbol: str, option_type: str, limit: int = 5) -> str:
        """Fetch past outcomes for the same symbol and option type, formatting a summary string."""
        try:
            async with self._database_manager.session() as session:
                result = await session.execute(
                    select(PositionRecord)
                    .where(PositionRecord.symbol == symbol)
                    .where(PositionRecord.option_type == option_type)
                    .order_by(PositionRecord.created_at.desc())
                    .limit(limit)
                )
                records = result.scalars().all()

                if not records:
                    return "No historical trades found for this setup."

                wins = 0
                losses = 0
                for r in records:
                    if r.pnl > 0:
                        wins += 1
                    elif r.pnl < 0:
                        losses += 1

                total = len(records)
                summary = f"The last {total} times we traded {symbol} {option_type}, we had {wins} wins and {losses} losses."
                if losses > wins:
                    summary += " Proceed with caution."
                return summary
        except Exception as exc:
            logger.warn("trade_memory_lookup_failed", error=str(exc))
            return "Could not retrieve historical trades summary."
class TradeMemoryCompat:
    """Compatibility class if needed."""
