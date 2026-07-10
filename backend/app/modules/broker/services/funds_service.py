"""FundsService implementation."""

import structlog
from backend.app.modules.broker.adapters.upstox_rest_client import UpstoxRestClient
from backend.app.modules.broker.domain.entities import BrokerFunds

logger = structlog.get_logger(__name__)


class FundsService:
    """Queries Upstox API to fetch buying power, available margin, and utilized funds."""

    def __init__(self, rest_client: UpstoxRestClient) -> None:
        self._rest_client = rest_client

    async def get_funds(self) -> BrokerFunds:
        """Fetch cash and margin states from Upstox limits API."""
        res = await self._rest_client.request("GET", "user/get-funds-and-margin")
        
        # Upstox separates by segment: equity and commodity
        equity_data = res.get("data", {}).get("equity", {})
        
        available_margin = float(equity_data.get("available_margin", 0.0))
        used_margin = float(equity_data.get("used_margin", 0.0))
        
        # Total balance is the sum of available and used
        total_balance = available_margin + used_margin
        
        return BrokerFunds(
            available_cash=available_margin,
            margin=total_balance,
            used_margin=used_margin,
            available_margin=available_margin,
            buying_power=available_margin,
        )
