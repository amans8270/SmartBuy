"""PositionService implementation."""

import structlog
from backend.app.modules.broker.adapters.upstox_rest_client import UpstoxRestClient
from backend.app.modules.broker.domain.entities import BrokerPosition
from backend.app.modules.broker.repositories.position_repository import PositionRepository

logger = structlog.get_logger(__name__)


class PositionService:
    """Queries, caches, and details active net positions from Upstox API."""

    def __init__(self, rest_client: UpstoxRestClient, repository: PositionRepository) -> None:
        self._rest_client = rest_client
        self._repository = repository

    async def get_positions(self) -> list[BrokerPosition]:
        """Fetch positions from Upstox, update cache, and return list."""
        try:
            res = await self._rest_client.request("GET", "portfolio/positions")
            positions_list = res.get("data", [])
            
            entities = []
            for p in positions_list:
                symbol = p.get("instrument_token") or p.get("symbol", "")
                
                # Derive option type
                option_type = "NONE"
                if "CE" in symbol:
                    option_type = "CE"
                elif "PE" in symbol:
                    option_type = "PE"
                    
                position_key = f"{symbol}:{option_type}"
                quantity = int(p.get("quantity", 0))
                
                # Entry price calculation if not explicit: average of buy amount / buy qty
                buy_qty = float(p.get("buy_quantity", 0))
                buy_amount = float(p.get("buy_amount", 0))
                entry_price = (buy_amount / buy_qty) if buy_qty > 0 else 0.0
                
                pos = BrokerPosition(
                    position_key=position_key,
                    symbol=symbol,
                    option_type=option_type,
                    quantity=quantity,
                    entry_price=entry_price,
                    current_price=float(p.get("last_price", 0.0)),
                    pnl=float(p.get("pnl", 0.0)),
                    realized_pnl=float(p.get("realized_pnl", 0.0)),
                    unrealized_pnl=float(p.get("unrealized_pnl", 0.0)),
                )
                entities.append(pos)
                
            # Update local repository cache
            await self._repository.delete_all()
            await self._repository.save_all(entities)
            return entities
            
        except Exception as ex:
            logger.error("Failed to sync broker positions", error=str(ex))
            # Return cached data on failure
            return await self._repository.get_all()
