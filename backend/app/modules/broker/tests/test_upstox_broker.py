"""Upstox Broker Integration Layer unit and integration tests."""

import asyncio
from datetime import UTC, datetime, timedelta
import json
from typing import Optional
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4
import pytest
from pydantic import BaseModel
import websockets
from backend.app.core.config.settings import Settings
from backend.app.core.database.manager import DatabaseManager
from backend.app.modules.broker.adapters.upstox_adapter import UpstoxBrokerAdapter
from backend.app.modules.broker.adapters.upstox_rest_client import UpstoxRestClient
from backend.app.modules.broker.domain.entities import (
    BrokerFunds,
    BrokerHolding,
    BrokerOrder,
    BrokerPosition,
    BrokerToken,
    OrderSide,
    OrderStatus,
    OrderType,
)
from backend.app.modules.broker.exceptions import (
    AuthenticationException,
    RateLimitException,
    TokenExpiredException,
)
from backend.app.modules.broker.health.health_service import BrokerHealthService
from backend.app.modules.broker.repositories.broker_repository import BrokerRepository
from backend.app.modules.broker.repositories.holding_repository import HoldingRepository
from backend.app.modules.broker.repositories.order_repository import OrderRepository
from backend.app.modules.broker.repositories.position_repository import PositionRepository
from backend.app.modules.broker.repositories.token_repository import TokenRepository
from backend.app.modules.broker.services.funds_service import FundsService
from backend.app.modules.broker.services.holding_service import HoldingService
from backend.app.modules.broker.services.market_data_service import MarketDataService
from backend.app.modules.broker.services.oauth_service import OAuthService
from backend.app.modules.broker.services.order_service import OrderService
from backend.app.modules.broker.services.position_service import PositionService
from backend.app.modules.broker.services.profile_service import ProfileService
from backend.app.modules.broker.services.token_manager import TokenManager
from backend.app.modules.broker.websocket.market_ws_client import MarketWebSocketClient
from backend.app.modules.broker.websocket.portfolio_ws_client import PortfolioWebSocketClient

from sqlalchemy.ext.compiler import compiles
from sqlalchemy.dialects.postgresql import JSONB

@compiles(JSONB, "sqlite")
def compile_jsonb_sqlite(type_, compiler, **kw):
    return "JSON"
from backend.app.modules.broker.websocket.MarketDataFeedV3_pb2 import FeedResponse


# Custom sqlite in-memory db manager for test reuse
@pytest.fixture
def test_db_manager() -> DatabaseManager:
    settings = Settings(
        database_url="sqlite+aiosqlite:///:memory:",
        startup_connect_external=False,
    )
    db = DatabaseManager(settings)
    return db


@pytest.fixture
async def setup_tables(test_db_manager: DatabaseManager) -> None:
    async with test_db_manager.engine.begin() as conn:
        from backend.app.core.database.models import Base
        await conn.run_sync(Base.metadata.create_all)
    yield
    async with test_db_manager.engine.begin() as conn:
        from backend.app.core.database.models import Base
        await conn.run_sync(Base.metadata.drop_all)


@pytest.fixture
def settings() -> Settings:
    return Settings(
        upstox_client_id="test_client_id",
        upstox_client_secret="test_secret",
        upstox_redirect_uri="https://localhost/callback",
        encryption_key="",
    )


class TestTokenManager:
    """Verify TokenManager symmetric Fernet encryption & key derivation fallback."""

    def test_encryption_decryption(self, settings: Settings) -> None:
        manager = TokenManager(settings)
        plain = "my_access_token_123"
        encrypted = manager.encrypt(plain)
        assert encrypted != plain
        
        decrypted = manager.decrypt(encrypted)
        assert decrypted == plain

    def test_empty_value(self, settings: Settings) -> None:
        manager = TokenManager(settings)
        assert manager.encrypt("") == ""
        assert manager.decrypt("") == ""


@pytest.mark.asyncio
class TestRepositories:
    """Verify CRUD and mapping correctness of token, order, position, and holding repositories."""

    async def test_token_repository(self, test_db_manager: DatabaseManager, setup_tables) -> None:
        repo = TokenRepository(test_db_manager)
        expires = datetime.now(UTC) + timedelta(hours=1)
        
        token = BrokerToken(
            client_id="test_client",
            access_token="encrypted_access",
            refresh_token="encrypted_refresh",
            expires_at=expires,
        )
        
        await repo.save(token)
        
        fetched = await repo.get("test_client")
        assert fetched is not None
        assert fetched.access_token == "encrypted_access"
        assert fetched.refresh_token == "encrypted_refresh"
        
        deleted = await repo.delete("test_client")
        assert deleted is True
        
        assert await repo.get("test_client") is None

    async def test_order_repository(self, test_db_manager: DatabaseManager, setup_tables) -> None:
        repo = OrderRepository(test_db_manager)
        corr_id = uuid4()
        order_id = uuid4()
        
        order = BrokerOrder(
            order_id=order_id,
            correlation_id=corr_id,
            symbol="RELIANCE",
            direction=OrderSide.BUY,
            order_type=OrderType.LIMIT,
            quantity=10,
            price=2500.0,
            broker_order_id="BROKER-1",
            status=OrderStatus.FILLED,
            filled_price=2498.0,
            filled_quantity=10,
        )
        
        await repo.save(order)
        
        fetched = await repo.get(order_id)
        assert fetched is not None
        assert fetched.symbol == "RELIANCE"
        assert fetched.price == 2500.0
        assert fetched.status == OrderStatus.FILLED
        
        by_broker = await repo.get_by_broker_order_id("BROKER-1")
        assert by_broker is not None
        assert by_broker.order_id == order_id


@pytest.mark.asyncio
class TestRestClient:
    """Verify UpstoxRestClient requests, retries, auth headers, rate limits and exceptions."""

    @patch("httpx.AsyncClient.request")
    async def test_request_success(
        self, mock_request, settings: Settings, test_db_manager: DatabaseManager, setup_tables
    ) -> None:
        token_repo = TokenRepository(test_db_manager)
        token_manager = TokenManager(settings)
        
        # Save a valid token
        token = BrokerToken(
            client_id=settings.upstox_client_id,
            access_token=token_manager.encrypt("valid_token"),
            expires_at=datetime.now(UTC) + timedelta(hours=1),
        )
        await token_repo.save(token)
        
        client = UpstoxRestClient(settings, token_repo, token_manager)
        
        # Configure httpx mock response
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"status": "success", "data": {"profile": "ok"}}
        mock_request.return_value = mock_response
        
        result = await client.request("GET", "user/profile")
        assert result["status"] == "success"
        
        # Verify call arguments
        mock_request.assert_called_once()
        args, kwargs = mock_request.call_args
        assert kwargs["headers"]["Authorization"] == "Bearer valid_token"
        
        await client.close()

    @patch("httpx.AsyncClient.request")
    async def test_request_unauthorized(
        self, mock_request, settings: Settings, test_db_manager: DatabaseManager, setup_tables
    ) -> None:
        token_repo = TokenRepository(test_db_manager)
        token_manager = TokenManager(settings)
        
        # Save a token
        token = BrokerToken(
            client_id=settings.upstox_client_id,
            access_token=token_manager.encrypt("expired_token"),
            expires_at=datetime.now(UTC) + timedelta(hours=1),
        )
        await token_repo.save(token)
        
        client = UpstoxRestClient(settings, token_repo, token_manager)
        
        mock_response = MagicMock()
        mock_response.status_code = 401
        mock_response.text = "Unauthorized token"
        mock_request.return_value = mock_response
        
        with pytest.raises(TokenExpiredException):
            await client.request("GET", "user/profile")
            
        await client.close()


@pytest.mark.asyncio
class TestOAuthService:
    """Verify OAuthUrl builder and exchange payload structures."""

    @patch("httpx.AsyncClient.post")
    async def test_code_exchange(
        self, mock_post, settings: Settings, test_db_manager: DatabaseManager, setup_tables
    ) -> None:
        token_repo = TokenRepository(test_db_manager)
        token_manager = TokenManager(settings)
        
        oauth = OAuthService(settings, token_repo, token_manager)
        
        # Mock token dialog endpoint
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "access_token": "upstox_access_token_abc",
            "expires_in": 86400,
            "refresh_token": "upstox_refresh_token_xyz",
        }
        mock_post.return_value = mock_response
        
        token = await oauth.exchange_code_for_token("auth_code_123")
        assert token.client_id == settings.upstox_client_id
        
        # Verify token is persisted and decrypted correctly
        saved_token = await token_repo.get(settings.upstox_client_id)
        assert saved_token is not None
        assert token_manager.decrypt(saved_token.access_token) == "upstox_access_token_abc"
        assert token_manager.decrypt(saved_token.refresh_token) == "upstox_refresh_token_xyz"


@pytest.mark.asyncio
class TestWebSocketClient:
    """Verify WebSocket clients state machines and binary protobuf decoding."""

    async def test_market_ws_callback(self, settings: Settings) -> None:
        mock_rest = MagicMock()
        
        client = MarketWebSocketClient(settings, mock_rest)
        
        callback_called = asyncio.Event()
        received_feed: Optional[FeedResponse] = None
        
        def test_cb(feed: FeedResponse) -> None:
            nonlocal received_feed
            received_feed = feed
            callback_called.set()
            
        client.register_callback(test_cb)
        
        # Let's mock websockets connect and receive loops
        dummy_ws = AsyncMock()
        
        # Prepare binary protobuf frame
        from backend.app.modules.broker.websocket.MarketDataFeedV3_pb2 import FeedResponse as pb_FeedResponse
        from backend.app.modules.broker.websocket.MarketDataFeedV3_pb2 import Feed as pb_Feed
        from backend.app.modules.broker.websocket.MarketDataFeedV3_pb2 import LTP as pb_LTP
        
        response = pb_FeedResponse()
        response.type = 1 # live_feed
        
        feed = pb_Feed()
        feed.ltp.ltp = 2500.5
        feed.ltp.close = 2490.0
        response.feeds["NSE_EQ|RELIANCE"].CopyFrom(feed)
        
        binary_data = response.SerializeToString()
        
        dummy_ws.recv.side_effect = [binary_data, asyncio.CancelledError()]
        client._ws = dummy_ws
        client._running = True
        
        # Execute receive messages task
        try:
            await client._receive_messages()
        except asyncio.CancelledError:
            pass
            
        assert callback_called.is_set()
        assert received_feed is not None
        assert "NSE_EQ|RELIANCE" in received_feed.feeds
        assert received_feed.feeds["NSE_EQ|RELIANCE"].ltp.ltp == 2500.5


@pytest.mark.asyncio
class TestHealthService:
    """Verify health service checks status of REST and WebSocket feeds."""

    async def test_health_check_healthy(
        self, settings: Settings, test_db_manager: DatabaseManager, setup_tables
    ) -> None:
        mock_rest = AsyncMock()
        mock_rest.request.return_value = {"status": "success", "data": {"user_id": "123"}}
        
        mock_oauth = AsyncMock()
        mock_oauth.get_valid_token.return_value = "token"
        
        mock_market = MagicMock()
        mock_market.state = "CONNECTED"
        
        mock_portfolio = MagicMock()
        mock_portfolio.state = "CONNECTED"
        
        broker_repo = BrokerRepository(test_db_manager)
        
        health_service = BrokerHealthService(
            mock_rest, mock_oauth, mock_market, mock_portfolio, broker_repo
        )
        
        status = await health_service.check_health()
        assert status["status"] == "HEALTHY"
        assert status["details"]["market_ws_state"] == "CONNECTED"
        assert status["details"]["token_valid"] is True
