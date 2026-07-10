"""Upstox Broker adapter implementing IBroker interface."""

from datetime import UTC, datetime
from typing import Any, Optional
import structlog
from backend.app.modules.broker.adapters.upstox_rest_client import UpstoxRestClient
from backend.app.modules.broker.domain.entities import (
    BrokerFunds,
    BrokerHolding,
    BrokerOrder,
    BrokerPosition,
    BrokerProfile,
    BrokerToken,
    BrokerTrade,
    MarketQuote,
    OptionChain,
    OrderSide,
)
from backend.app.modules.broker.health.health_service import BrokerHealthService
from backend.app.modules.broker.interfaces.broker import IBroker
from backend.app.modules.broker.services.funds_service import FundsService
from backend.app.modules.broker.services.holding_service import HoldingService
from backend.app.modules.broker.services.market_data_service import MarketDataService
from backend.app.modules.broker.services.oauth_service import OAuthService
from backend.app.modules.broker.services.order_service import OrderService
from backend.app.modules.broker.services.position_service import PositionService
from backend.app.modules.broker.services.profile_service import ProfileService
from backend.app.modules.broker.websocket.market_ws_client import MarketWebSocketClient
from backend.app.modules.broker.websocket.portfolio_ws_client import PortfolioWebSocketClient

logger = structlog.get_logger(__name__)


class UpstoxBrokerAdapter(IBroker):
    """Concrete adapter connecting SmartBuy trading kernel to Upstox APIs."""

    def __init__(
        self,
        rest_client: UpstoxRestClient,
        oauth_service: OAuthService,
        profile_service: ProfileService,
        funds_service: FundsService,
        position_service: PositionService,
        holding_service: HoldingService,
        order_service: OrderService,
        market_data_service: MarketDataService,
        market_ws: MarketWebSocketClient,
        portfolio_ws: PortfolioWebSocketClient,
        health_service: BrokerHealthService,
    ) -> None:
        self._rest_client = rest_client
        self._oauth_service = oauth_service
        self._profile_service = profile_service
        self._funds_service = funds_service
        self._position_service = position_service
        self._holding_service = holding_service
        self._order_service = order_service
        self._market_data_service = market_data_service
        self._market_ws = market_ws
        self._portfolio_ws = portfolio_ws
        self._health_service = health_service

    async def authenticate(self, auth_code: str) -> BrokerToken:
        """Authenticate code exchange flow."""
        return await self._oauth_service.exchange_code_for_token(auth_code)

    async def refresh_token(self) -> BrokerToken:
        """Standard OAuth refresh exchange."""
        # Upstox doesn't support automatic refresh token exchange directly on public v2 endpoints,
        # but we check validity of current token or throw.
        token = await self._oauth_service.get_valid_token()
        if not token:
            logger.warn("Token expired. Client needs to re-authenticate via OAuth flow.")
            raise Exception("Token expired. Re-authentication required.")
        # Returns current active token record
        broker_token = await self._oauth_service._token_repository.get(self._oauth_service._client_id)
        if not broker_token:
            raise Exception("Token session not found.")
        return broker_token

    async def logout(self) -> bool:
        """Disconnect WebSocket clients and discard token."""
        await self._market_ws.disconnect()
        await self._portfolio_ws.disconnect()
        return await self._oauth_service.logout()

    async def get_profile(self) -> BrokerProfile:
        """Fetch user profile."""
        return await self._profile_service.get_profile()

    async def get_funds(self) -> BrokerFunds:
        """Fetch balance totals."""
        return await self._funds_service.get_funds()

    async def get_positions(self) -> list[BrokerPosition]:
        """Fetch net active positions."""
        return await self._position_service.get_positions()

    async def get_holdings(self) -> list[BrokerHolding]:
        """Fetch asset portfolio holdings."""
        return await self._holding_service.get_holdings()

    async def place_order(self, order: BrokerOrder) -> BrokerOrder:
        """Submit a new order."""
        return await self._order_service.place_order(order)

    async def modify_order(
        self,
        broker_order_id: str,
        quantity: int,
        price: Optional[float] = None,
        trigger_price: Optional[float] = None,
    ) -> BrokerOrder:
        """Modify an existing order."""
        return await self._order_service.modify_order(
            broker_order_id=broker_order_id,
            quantity=quantity,
            price=price,
            trigger_price=trigger_price,
        )

    async def cancel_order(self, broker_order_id: str) -> bool:
        """Cancel an open order."""
        return await self._order_service.cancel_order(broker_order_id)

    async def get_order(self, broker_order_id: str) -> BrokerOrder:
        """Query single order status."""
        return await self._order_service.get_order(broker_order_id)

    async def get_orders(self) -> list[BrokerOrder]:
        """Fetch daily orders."""
        return await self._order_service.get_orders()

    async def get_trades(self) -> list[BrokerTrade]:
        """Fetch trade execution history logs for session."""
        try:
            res = await self._rest_client.request("GET", "order/trades")
            trades_list = res.get("data", [])
            
            results = []
            for t in trades_list:
                timestamp_str = t.get("order_timestamp")
                if timestamp_str:
                    try:
                        dt = datetime.fromisoformat(timestamp_str)
                    except Exception:
                        dt = datetime.now(UTC)
                else:
                    dt = datetime.now(UTC)
                    
                results.append(
                    BrokerTrade(
                        trade_id=t.get("trade_id", ""),
                        order_id=t.get("order_id", ""),  # UUID from API or fallback
                        broker_order_id=t.get("order_id", ""),
                        symbol=t.get("instrument_token", ""),
                        direction=OrderSide(t.get("transaction_type", "BUY")),
                        quantity=int(t.get("quantity", 0)),
                        price=float(t.get("trade_price", 0.0) or t.get("average_price", 0.0)),
                        timestamp=dt,
                    )
                )
            return results
        except Exception as ex:
            logger.error("Failed to query trades from Upstox API", error=str(ex))
            return []

    async def get_option_chain(self, symbol: str, expiry: str) -> OptionChain:
        """Fetch option chain contracts list."""
        return await self._market_data_service.get_option_chain(symbol, expiry)

    async def get_market_quote(self, symbol: str) -> MarketQuote:
        """Fetch stock market price quotes."""
        return await self._market_data_service.get_market_quote(symbol)

    async def subscribe_market_feed(self, symbol: str) -> bool:
        """Subscribe stream data feeds."""
        await self._market_ws.connect()
        return await self._market_ws.subscribe(symbol)

    async def subscribe_portfolio_feed(self) -> bool:
        """Subscribe portfolio stream updates."""
        await self._portfolio_ws.connect()
        return True

    async def health(self) -> dict[str, Any]:
        """Verify module health status."""
        return await self._health_service.check_health()
