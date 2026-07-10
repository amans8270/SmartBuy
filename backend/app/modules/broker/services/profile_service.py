"""ProfileService implementation."""

import structlog
from backend.app.modules.broker.adapters.upstox_rest_client import UpstoxRestClient
from backend.app.modules.broker.domain.entities import BrokerProfile

logger = structlog.get_logger(__name__)


class ProfileService:
    """Queries user profile configuration from Upstox API."""

    def __init__(self, rest_client: UpstoxRestClient, client_id: str) -> None:
        self._rest_client = rest_client
        self._client_id = client_id

    async def get_profile(self) -> BrokerProfile:
        """Fetch broker profile from Upstox user endpoint."""
        res = await self._rest_client.request("GET", "user/profile")
        data = res.get("data", {})
        
        return BrokerProfile(
            client_id=self._client_id,
            exchange_permissions=data.get("exchanges", []),
            segments=data.get("products", []),
            broker_name=data.get("broker_name", "Upstox"),
            user_id=data.get("user_id", ""),
        )
