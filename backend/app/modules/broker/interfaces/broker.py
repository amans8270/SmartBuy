"""Broker interface abstraction."""

from abc import ABC, abstractmethod
from typing import Any, Optional
from backend.app.modules.broker.domain.entities import (
    BrokerFunds,
    BrokerHolding,
    BrokerOrder,
    BrokerPosition,
    BrokerProfile,
    BrokerToken,
    BrokerTrade,
    HistoricalCandle,
    MarketQuote,
    OptionChain,
)


class IBroker(ABC):
    """Abstract interface representing all broker interactions (REST + WebSockets)."""

    @abstractmethod
    async def authenticate(self, auth_code: str) -> BrokerToken:
        """Authenticate using authorization code flow."""

    @abstractmethod
    async def refresh_token(self) -> BrokerToken:
        """Refresh the active access token using the stored refresh token."""

    @abstractmethod
    async def logout(self) -> bool:
        """Invalidate the session and log out the client."""

    @abstractmethod
    async def get_profile(self) -> BrokerProfile:
        """Fetch client profile information."""

    @abstractmethod
    async def get_funds(self) -> BrokerFunds:
        """Query detailed cash, used margin, and buying power balances."""

    @abstractmethod
    async def get_positions(self) -> list[BrokerPosition]:
        """Fetch live net positions."""

    @abstractmethod
    async def get_holdings(self) -> list[BrokerHolding]:
        """Fetch portfolio holdings."""

    @abstractmethod
    async def place_order(self, order: BrokerOrder) -> BrokerOrder:
        """Submit a new order."""

    @abstractmethod
    async def modify_order(
        self,
        broker_order_id: str,
        quantity: int,
        price: Optional[float] = None,
        trigger_price: Optional[float] = None,
    ) -> BrokerOrder:
        """Modify an existing open order."""

    @abstractmethod
    async def cancel_order(self, broker_order_id: str) -> bool:
        """Cancel an open order."""

    @abstractmethod
    async def get_order(self, broker_order_id: str) -> BrokerOrder:
        """Fetch detailed status of a specific order."""

    @abstractmethod
    async def get_orders(self) -> list[BrokerOrder]:
        """Fetch all orders for the current day."""

    @abstractmethod
    async def get_trades(self) -> list[BrokerTrade]:
        """Fetch all trade executions for the current session."""

    @abstractmethod
    async def get_option_chain(self, symbol: str, expiry: str) -> OptionChain:
        """Retrieve option chain for a given underlying symbol and expiry."""

    @abstractmethod
    async def get_market_quote(self, symbol: str) -> MarketQuote:
        """Query current market price and OHLC data for a symbol."""

    @abstractmethod
    async def subscribe_market_feed(self, symbol: str) -> bool:
        """Subscribe to live market feeds for a symbol."""

    @abstractmethod
    async def subscribe_portfolio_feed(self) -> bool:
        """Subscribe to live portfolio updates (orders, trades, positions)."""

    @abstractmethod
    async def health(self) -> dict[str, Any]:
        """Check REST and stream connectivity health states."""
