"""TokenRepository implementation."""

from typing import Optional
from sqlalchemy import select
from backend.app.core.database.manager import DatabaseManager
from backend.app.core.database.models import BrokerTokenRecord
from backend.app.modules.broker.domain.entities import BrokerToken


class TokenRepository:
    """Handles persistence of encrypted client tokens."""

    def __init__(self, db_manager: DatabaseManager) -> None:
        self._db_manager = db_manager

    async def save(self, token: BrokerToken) -> None:
        """Upsert token configuration in database."""
        async with self._db_manager.session() as session:
            record = await session.get(BrokerTokenRecord, token.client_id)
            if record:
                record.access_token = token.access_token
                record.refresh_token = token.refresh_token
                record.expires_at = token.expires_at
            else:
                record = BrokerTokenRecord(
                    client_id=token.client_id,
                    access_token=token.access_token,
                    refresh_token=token.refresh_token,
                    expires_at=token.expires_at,
                )
                session.add(record)
            await session.commit()

    async def get(self, client_id: str) -> Optional[BrokerToken]:
        """Fetch token by client ID."""
        async with self._db_manager.session() as session:
            record = await session.get(BrokerTokenRecord, client_id)
            if record:
                return BrokerToken(
                    client_id=record.client_id,
                    access_token=record.access_token,
                    refresh_token=record.refresh_token,
                    expires_at=record.expires_at,
                )
            return None

    async def delete(self, client_id: str) -> bool:
        """Remove tokens from database."""
        async with self._db_manager.session() as session:
            record = await session.get(BrokerTokenRecord, client_id)
            if record:
                await session.delete(record)
                await session.commit()
                return True
            return False
