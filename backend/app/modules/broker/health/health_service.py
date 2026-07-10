"""BrokerHealthService implementation."""

from datetime import UTC, datetime
import time
from typing import Any
import structlog
from backend.app.modules.broker.adapters.upstox_rest_client import UpstoxRestClient
from backend.app.modules.broker.repositories.broker_repository import BrokerRepository
from backend.app.modules.broker.services.oauth_service import OAuthService
from backend.app.modules.broker.websocket.market_ws_client import MarketWebSocketClient
from backend.app.modules.broker.websocket.portfolio_ws_client import PortfolioWebSocketClient

logger = structlog.get_logger(__name__)


class BrokerHealthService:
    """Monitors REST connectivity, WebSocket states, credentials validity, and response latencies."""

    def __init__(
        self,
        rest_client: UpstoxRestClient,
        oauth_service: OAuthService,
        market_ws: MarketWebSocketClient,
        portfolio_ws: PortfolioWebSocketClient,
        broker_repository: BrokerRepository,
    ) -> None:
        self._rest_client = rest_client
        self._oauth_service = oauth_service
        self._market_ws = market_ws
        self._portfolio_ws = portfolio_ws
        self._broker_repository = broker_repository
        
        # Internal state tracking for metrics
        self._last_market_message_at: float = 0.0
        self._last_portfolio_message_at: float = 0.0
        
        # Register stream heartbeat monitors
        self._market_ws.register_callback(self._on_market_message)
        self._portfolio_ws.register_callback(self._on_portfolio_message)

    def _on_market_message(self, message: Any) -> None:
        self._last_market_message_at = time.time()

    def _on_portfolio_message(self, message: Any) -> None:
        self._last_portfolio_message_at = time.time()

    async def check_health(self) -> dict[str, Any]:
        """Verify REST API, WebSocket streams, and OAuth tokens, saving results to database."""
        checked_at = datetime.now(UTC)
        
        # 1. Check OAuth Token validity
        has_valid_token = False
        try:
            token = await self._oauth_service.get_valid_token()
            has_valid_token = token is not None
        except Exception:
            pass
            
        # 2. Check REST API connectivity and latency
        rest_status = "UNHEALTHY"
        rest_latency = 0.0
        if has_valid_token:
            start_time = time.time()
            try:
                # Execute simple quick API call
                await self._rest_client.request("GET", "user/profile")
                rest_status = "HEALTHY"
                rest_latency = time.time() - start_time
            except Exception as ex:
                logger.error("REST health check API call failed", error=str(ex))
                rest_status = "UNHEALTHY"
        else:
            rest_status = "NO_AUTH"
            
        # 3. Check WebSockets
        market_ws_state = self._market_ws.state
        portfolio_ws_state = self._portfolio_ws.state
        
        market_last_msg_delay = (
            time.time() - self._last_market_message_at
            if self._last_market_message_at > 0
            else -1.0
        )
        portfolio_last_msg_delay = (
            time.time() - self._last_portfolio_message_at
            if self._last_portfolio_message_at > 0
            else -1.0
        )
        
        details = {
            "token_valid": has_valid_token,
            "rest_status": rest_status,
            "rest_latency_seconds": round(rest_latency, 3),
            "market_ws_state": market_ws_state,
            "portfolio_ws_state": portfolio_ws_state,
            "market_last_message_delay": round(market_last_msg_delay, 1),
            "portfolio_last_message_delay": round(portfolio_last_msg_delay, 1),
            "checked_at": checked_at.isoformat(),
        }
        
        overall_status = "HEALTHY"
        if rest_status == "UNHEALTHY" or market_ws_state != "CONNECTED" or portfolio_ws_state != "CONNECTED":
            overall_status = "DEGRADED"
        if rest_status == "NO_AUTH":
            overall_status = "UNHEALTHY"
            
        # Save to health repository
        try:
            await self._broker_repository.save_health(
                service_name="upstox_broker",
                status=overall_status,
                details=details,
            )
        except Exception as ex:
            logger.error("Failed to persist broker health audit", error=str(ex))
            
        return {
            "status": overall_status,
            "details": details,
        }
