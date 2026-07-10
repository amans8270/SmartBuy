"""WebSocket client for Upstox Portfolio Stream Feed."""

import asyncio
import json
from typing import Any, Callable, Optional
import structlog
import websockets
from websockets.exceptions import ConnectionClosed
from backend.app.core.config.settings import Settings
from backend.app.modules.broker.adapters.upstox_rest_client import UpstoxRestClient

logger = structlog.get_logger(__name__)


class PortfolioWebSocketClient:
    """Manages WebSocket stream subscription for Upstox Portfolio updates (orders, positions, trades)."""

    def __init__(self, settings: Settings, rest_client: UpstoxRestClient) -> None:
        self._settings = settings
        self._rest_client = rest_client
        self._ws: Optional[websockets.WebSocketClientProtocol] = None
        self._callbacks: list[Callable[[dict[str, Any]], Any]] = []
        self._state: str = "DISCONNECTED"
        self._connect_task: Optional[asyncio.Task] = None
        self._receive_task: Optional[asyncio.Task] = None
        self._running: bool = False

    @property
    def state(self) -> str:
        """Return connection state."""
        return self._state

    def register_callback(self, callback: Callable[[dict[str, Any]], Any]) -> None:
        """Register a callback for json updates."""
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
        logger.info("Portfolio WebSocket disconnected.")

    async def _connection_loop(self) -> None:
        """Manages automatic reconnection with exponential backoff."""
        attempt = 0
        while self._running:
            self._state = "CONNECTING"
            try:
                # 1. Authorize WebSocket connection URL
                auth_res = await self._rest_client.request(
                    "GET", "feed/portfolio-stream-feed/authorize"
                )
                ws_url = auth_res["data"]["authorizedRedirectUri"]
                
                logger.info("Connecting to Upstox Portfolio WebSocket", url=ws_url)
                
                async with websockets.connect(
                    ws_url,
                    ping_interval=20,
                    ping_timeout=10,
                ) as ws:
                    self._ws = ws
                    self._state = "CONNECTED"
                    attempt = 0
                    logger.info("Upstox Portfolio WebSocket connected successfully.")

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
                    "Portfolio WebSocket connection error. Reconnecting...",
                    error=str(ex),
                    retry_delay_seconds=delay,
                    attempt=attempt,
                )
                await asyncio.sleep(delay)

    async def _receive_messages(self) -> None:
        """Listen to incoming JSON messages and trigger callbacks."""
        try:
            while self._running and self._ws:
                message = await self._ws.recv()
                
                # Portfolio update is in JSON format
                try:
                    payload = json.loads(message)
                    for cb in self._callbacks:
                        try:
                            if asyncio.iscoroutinefunction(cb):
                                await cb(payload)
                            else:
                                cb(payload)
                        except Exception as cb_err:
                            logger.error("Callback error", error=str(cb_err))
                except Exception as parse_ex:
                    logger.error("Failed to parse portfolio payload as JSON", error=str(parse_ex))
        except ConnectionClosed:
            logger.warn("Portfolio WebSocket connection closed by server.")
        except Exception as ex:
            logger.error("Error receiving Portfolio WebSocket messages", error=str(ex))
        finally:
            self._state = "DISCONNECTED"
