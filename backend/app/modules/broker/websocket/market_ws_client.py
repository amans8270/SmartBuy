"""WebSocket client for Upstox V3 Market Data Feed."""

import asyncio
import json
import logging
from typing import Any, Callable, Optional, Set
import structlog
import websockets
from websockets.exceptions import ConnectionClosed
from backend.app.core.config.settings import Settings
from backend.app.modules.broker.adapters.upstox_rest_client import UpstoxRestClient
from backend.app.modules.broker.websocket.MarketDataFeedV3_pb2 import FeedResponse

logger = structlog.get_logger(__name__)


class MarketWebSocketClient:
    """Manages WebSocket stream subscription and Protobuf parsing for Upstox V3 Market Data."""

    def __init__(self, settings: Settings, rest_client: UpstoxRestClient) -> None:
        self._settings = settings
        self._rest_client = rest_client
        self._ws: Optional[websockets.WebSocketClientProtocol] = None
        self._subscribed_symbols: Set[str] = set()
        self._callbacks: list[Callable[[FeedResponse], Any]] = []
        self._state: str = "DISCONNECTED"
        self._connect_task: Optional[asyncio.Task] = None
        self._receive_task: Optional[asyncio.Task] = None
        self._running: bool = False

    @property
    def state(self) -> str:
        """Return the current connection state."""
        return self._state

    def register_callback(self, callback: Callable[[FeedResponse], Any]) -> None:
        """Register a callback for decoded feed responses."""
        self._callbacks.append(callback)

    async def connect(self) -> None:
        """Start connection loop."""
        if self._running:
            return
        self._running = True
        self._connect_task = asyncio.create_task(self._connection_loop())

    async def disconnect(self) -> None:
        """Disconnect and stop stream."""
        self._running = False
        if self._ws:
            await self._ws.close()
        if self._connect_task:
            self._connect_task.cancel()
        if self._receive_task:
            self._receive_task.cancel()
        self._state = "DISCONNECTED"
        logger.info("Market WebSocket disconnected.")

    async def subscribe(self, symbol: str) -> bool:
        """Subscribe to a symbol."""
        self._subscribed_symbols.add(symbol)
        if self._ws and self._state == "CONNECTED":
            await self._send_subscription(symbol)
        return True

    async def _send_subscription(self, symbol: str) -> None:
        """Send Protobuf subscription message to Upstox."""
        sub_request = {
            "guid": "smartbuy-market-sub",
            "method": "sub",
            "data": {
                "mode": "full",
                "instrumentKeys": [symbol],
            },
        }
        # Upstox WebSocket expects subscription frame in binary format
        payload = bytes(json.dumps(sub_request), "utf-8")
        await self._ws.send(payload)
        logger.debug("Market feed subscription sent", symbol=symbol)

    async def _connection_loop(self) -> None:
        """Manages automatic reconnection with exponential backoff."""
        attempt = 0
        while self._running:
            self._state = "CONNECTING"
            try:
                # 1. Authorize WebSocket using Upstox V3 Market Data Feed authorize endpoint
                auth_res = await self._rest_client.analytics_request(
                    "GET", "v3/feed/market-data-feed/authorize"
                )
                ws_url = auth_res["data"]["authorizedRedirectUri"]
                
                logger.info("Connecting to Upstox Market WebSocket", url=ws_url)
                
                async with websockets.connect(
                    ws_url,
                    ping_interval=20,
                    ping_timeout=10,
                ) as ws:
                    self._ws = ws
                    self._state = "CONNECTED"
                    attempt = 0
                    logger.info("Upstox Market WebSocket connected successfully.")

                    # Re-subscribe to all previously requested symbols
                    for symbol in list(self._subscribed_symbols):
                        await self._send_subscription(symbol)

                    # Start receiving messages
                    self._receive_task = asyncio.create_task(self._receive_messages())
                    await self._receive_task

            except asyncio.CancelledError:
                break
            except Exception as ex:
                self._state = "DISCONNECTED"
                attempt += 1
                delay = min(2**attempt, 60)
                logger.error(
                    "Market WebSocket connection error. Reconnecting...",
                    error=str(ex),
                    retry_delay_seconds=delay,
                    attempt=attempt,
                )
                await asyncio.sleep(delay)

    async def _receive_messages(self) -> None:
        """Listen to incoming binary messages and trigger callbacks."""
        try:
            while self._running and self._ws:
                message = await self._ws.recv()
                if isinstance(message, bytes):
                    # Decode incoming payload as Protobuf FeedResponse
                    try:
                        feed_response = FeedResponse()
                        feed_response.ParseFromString(message)
                        for cb in self._callbacks:
                            try:
                                if asyncio.iscoroutinefunction(cb):
                                    await cb(feed_response)
                                else:
                                    cb(feed_response)
                            except Exception as cb_err:
                                logger.error("Callback error", error=str(cb_err))
                    except Exception as parse_ex:
                        logger.error("Failed to parse market feed Protobuf payload", error=str(parse_ex))
        except ConnectionClosed:
            logger.warn("WebSocket connection closed by server.")
        except Exception as ex:
            logger.error("Error receiving WebSocket messages", error=str(ex))
        finally:
            self._state = "DISCONNECTED"
