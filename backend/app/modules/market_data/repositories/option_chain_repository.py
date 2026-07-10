"""Option-chain repository."""

from uuid import uuid4

from sqlalchemy import select

from backend.app.core.database.manager import DatabaseManager
from backend.app.core.database.models import OptionChainRecord
from backend.app.modules.market_data.domain.entities import OptionChainData


class OptionChainRepository:
    """Persistence boundary for option-chain snapshots."""

    def __init__(self, database_manager: DatabaseManager) -> None:
        self._database_manager = database_manager

    async def save(self, option_chain: OptionChainData) -> None:
        """Persist an option-chain snapshot."""

        async with self._database_manager.session() as session:
            session.add(
                OptionChainRecord(
                    option_chain_id=uuid4(),
                    symbol=option_chain.symbol,
                    snapshot_timestamp=option_chain.snapshot_timestamp,
                    data=option_chain.model_dump(mode="json"),
                ),
            )
            await session.commit()

    async def get_latest(self, symbol: str) -> OptionChainData | None:
        """Return the latest option-chain snapshot for a symbol."""

        async with self._database_manager.session() as session:
            result = await session.execute(
                select(OptionChainRecord)
                .where(OptionChainRecord.symbol == symbol.upper())
                .order_by(OptionChainRecord.snapshot_timestamp.desc())
                .limit(1),
            )
            record = result.scalar_one_or_none()
            return OptionChainData.model_validate(record.data) if record else None
