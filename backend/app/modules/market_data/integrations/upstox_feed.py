"""Upstox Market Data Feed integration streaming live ticks from Upstox API v3."""

import asyncio
from datetime import datetime, timezone
from typing import Optional

import structlog

from backend.app.modules.broker.adapters.upstox_rest_client import UpstoxRestClient
from backend.app.modules.broker.websocket.market_ws_client import MarketWebSocketClient
from backend.app.modules.broker.websocket.MarketDataFeedV3_pb2 import FeedResponse
from backend.app.modules.market_data.domain.entities import Tick
from backend.app.modules.market_data.integrations.base_feed import BaseMarketFeed

logger = structlog.get_logger(__name__)


class UpstoxMarketFeed(BaseMarketFeed):
    """Acquires live market ticks and quotes directly from Upstox V3 Market Data Feed."""

    def __init__(
        self,
        market_ws: MarketWebSocketClient,
        rest_client: Optional[UpstoxRestClient] = None,
    ) -> None:
        super().__init__()
        self._ws = market_ws
        self._rest_client = rest_client
        self._symbols: set[str] = set()
        self._running = False

    async def start(self) -> None:
        """Start Upstox WebSocket feed and register protobuf tick callback."""
        self._running = True
        self._ws.register_callback(self._on_upstox_protobuf_feed)
        await self._ws.connect()
        logger.info("upstox_market_feed_started")

    async def stop(self) -> None:
        """Stop Upstox WebSocket feed."""
        self._running = False
        await self._ws.disconnect()
        logger.info("upstox_market_feed_stopped")

    async def subscribe_symbols(self, symbols: list[str]) -> None:
        """Subscribe to live Upstox stream for requested symbols."""
        for sym in symbols:
            upper_sym = sym.upper()
            self._symbols.add(upper_sym)
            await self._ws.subscribe(upper_sym)
        logger.info("upstox_market_feed_subscribed", symbols=symbols)

    async def _on_upstox_protobuf_feed(self, feed_response: FeedResponse) -> None:
        """Decode Upstox Protobuf FeedResponse into SmartBuy Tick entities."""
        if not self._running:
            return

        now = datetime.now(timezone.utc)
        for instrument_key, feed in feed_response.feeds.items():
            symbol = instrument_key.split("|")[-1].upper() if "|" in instrument_key else instrument_key.upper()
            
            # Extract price and volume from full quote or LTP
            price = 0.0
            volume = 0
            bid_price = 0.0
            ask_price = 0.0

            if feed.HasField("full"):
                price = feed.full.ltp
                volume = feed.full.volume
                if feed.full.bid:
                    bid_price = feed.full.bid[0].price
                if feed.full.ask:
                    ask_price = feed.full.ask[0].price
            elif feed.HasField("ltp"):
                price = feed.ltp.ltp

            if price <= 0.0:
                continue

            tick = Tick(
                symbol=symbol,
                price=price,
                volume=volume,
                timestamp=now,
                oi=0,
                bid=bid_price or round(price - 0.05, 2),
                ask=ask_price or round(price + 0.05, 2),
            )

            await self._trigger_tick(tick)
