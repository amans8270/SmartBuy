"""HoldingService implementation."""

import structlog
from backend.app.modules.broker.adapters.upstox_rest_client import UpstoxRestClient
from backend.app.modules.broker.domain.entities import BrokerHolding
from backend.app.modules.broker.repositories.holding_repository import HoldingRepository

logger = structlog.get_logger(__name__)


class HoldingService:
    """Queries, caches, and details long-term holdings from Upstox API."""

    def __init__(self, rest_client: UpstoxRestClient, repository: HoldingRepository) -> None:
        self._rest_client = rest_client
        self._repository = repository

    async def get_holdings(self) -> list[BrokerHolding]:
        """Fetch holdings from Upstox, update cache, and return list."""
        try:
            res = await self._rest_client.request("GET", "portfolio/long-term-holdings")
            holdings_list = res.get("data", [])
            
            entities = []
            for h in holdings_list:
                symbol = h.get("instrument_token") or h.get("symbol", "")
                holding_id = h.get("isin", symbol)
                
                hold = BrokerHolding(
                    holding_id=holding_id,
                    symbol=symbol,
                    average_price=float(h.get("average_price", 0.0)),
                    quantity=int(h.get("quantity", 0)),
                    current_value=float(h.get("current_value", 0.0)),
                )
                entities.append(hold)
                
            # Update cache
            await self._repository.delete_all()
            await self._repository.save_all(entities)
            return entities
            
        except Exception as ex:
            logger.error("Failed to sync broker holdings", error=str(ex))
            # Fallback to cache on error
            return await self._repository.get_all()
