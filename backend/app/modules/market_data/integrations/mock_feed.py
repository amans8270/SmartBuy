"""Mock market data feed integration for development."""

import asyncio
from datetime import date, datetime, timezone
import random
import structlog

from backend.app.modules.market_data.domain.entities import OptionChainData, OptionData, Tick
from backend.app.modules.market_data.integrations.base_feed import BaseMarketFeed

logger = structlog.get_logger(__name__)


class MockMarketFeed(BaseMarketFeed):
    """Generates realistic ticks and option chains in a background task."""

    def __init__(self, volatility: float = 0.02) -> None:
        super().__init__()
        self._volatility = volatility
        self._symbols: list[str] = []
        self._prices: dict[str, float] = {}
        self._running = False
        self._task: asyncio.Task | None = None

    async def start(self) -> None:
        """Start the mock data generation loop."""
        self._running = True
        self._task = asyncio.create_task(self._run_loop())
        logger.info("mock_market_feed_started")

    async def stop(self) -> None:
        """Stop mock data generation."""
        self._running = False
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
        logger.info("mock_market_feed_stopped")

    async def subscribe_symbols(self, symbols: list[str]) -> None:
        """Subscribe to additional symbols."""
        for sym in symbols:
            upper_sym = sym.upper()
            if upper_sym not in self._symbols:
                self._symbols.append(upper_sym)
                # Seed starting price
                if upper_sym == "NIFTY":
                    self._prices[upper_sym] = 24500.0
                elif upper_sym == "BANKNIFTY":
                    self._prices[upper_sym] = 52000.0
                elif upper_sym == "SENSEX":
                    self._prices[upper_sym] = 80000.0
                else:
                    self._prices[upper_sym] = 1000.0
        logger.info("mock_market_feed_subscribed", symbols=symbols)

    async def _run_loop(self) -> None:
        tick_counter = 0
        while self._running:
            try:
                await asyncio.sleep(1.0)
                now = datetime.now(timezone.utc)

                # Skip if no symbols
                if not self._symbols:
                    continue

                # Generate ticks
                for symbol in self._symbols:
                    last_price = self._prices.get(symbol, 100.0)
                    # Random walk
                    pct_change = random.normalvariate(0.0, self._volatility)
                    new_price = round(last_price * (1.0 + pct_change), 2)
                    self._prices[symbol] = new_price

                    volume = random.randint(10, 500)
                    oi = random.randint(10000, 50000)

                    tick = Tick(
                        symbol=symbol,
                        price=new_price,
                        volume=volume,
                        timestamp=now,
                        oi=oi,
                        bid=round(new_price - 0.05, 2),
                        ask=round(new_price + 0.05, 2),
                    )
                    await self._trigger_tick(tick)

                    # Periodically generate option chains (every 5 seconds)
                    if tick_counter % 5 == 0:
                        await self._generate_option_chain(symbol, new_price, now)

                tick_counter += 1

            except asyncio.CancelledError:
                break
            except Exception as exc:
                logger.exception("mock_feed_generation_failed", error=str(exc))

    async def _generate_option_chain(
        self, symbol: str, underlying_price: float, timestamp: datetime
    ) -> None:
        # Generate 11 strikes centered around underlying in steps of 50 or 10
        step = 50.0 if underlying_price > 10000 else 10.0
        center = round(underlying_price / step) * step
        strikes = [center + i * step for i in range(-5, 6)]

        processed_calls = []
        processed_puts = []

        expiry = date(timestamp.year, timestamp.month, timestamp.day)  # Mock daily expiry

        for strike in strikes:
            # Intrinsic values
            ce_intrinsic = max(0.0, underlying_price - strike)
            pe_intrinsic = max(0.0, strike - underlying_price)

            # Extrinsic values
            extrinsic = round(random.uniform(5.0, 30.0), 2)

            ce_price = round(ce_intrinsic + extrinsic, 2)
            pe_price = round(pe_intrinsic + extrinsic, 2)

            ce_oi = random.randint(100, 2000)
            pe_oi = random.randint(100, 2000)

            ce_vol = random.randint(50, 1000)
            pe_vol = random.randint(50, 1000)

            # Greeks will be calculated by the OptionChainProcessor
            processed_calls.append(
                {
                    "strike": strike,
                    "ce_price": ce_price,
                    "ce_oi": ce_oi,
                    "ce_volume": ce_vol,
                    "iv": 0.15,
                }
            )

            processed_puts.append(
                {
                    "strike": strike,
                    "pe_price": pe_price,
                    "pe_oi": pe_oi,
                    "pe_volume": pe_vol,
                    "iv": 0.15,
                }
            )

        # Trigger option chain handlers (OptionChainProcessor will convert raw dicts to OptionChainData)
        # However, for external integrations or base feed triggers, we can trigger raw or constructed.
        # Let's trigger OptionChainData inside the processor.
        # Wait, since the BaseMarketFeed registers OptionChainData handlers, we should pass constructed OptionChainData
        # but wait, the OptionChainProcessor parses option chain data.
        # Let's see: how do the feed and processor link?
        # The processor should be the one registered as a handler for the feed!
        # Wait, if the processor handles raw updates, then the feed should pass raw dicts, or the feed passes OptionChainData.
        # Let's design the feed so it triggers tick (Tick) and option chain (OptionChainData).
        # Wait, if the feed triggers OptionChainData, then the MockFeed itself needs to build it?
        # Yes! But wait, if the processor is responsible for calculating Greeks/PCR/moneyness, the feed can just pass
        # raw structures, or the processor can be called by a consumer.
        # Let's make the feed callback trigger OptionChainData. We can build it in the MockFeed with mock values,
        # and when the OptionChainProcessor processes it, it recalculates/updates Greeks/PCR/ATM if they are missing or if it needs to.
        # Alternatively, we can let OptionChainProcessor expose a method `process_raw_option_chain(...)` that receives the raw feed payload.
        # Let's do that! The processor can subscribe to raw options events or receive raw payloads.
        # Let's make OptionChainData in MockFeed:
        atm_strike = min(strikes, key=lambda s: abs(s - underlying_price))
        total_ce_oi = sum(c["ce_oi"] for c in processed_calls)
        total_pe_oi = sum(p["pe_oi"] for p in processed_puts)
        pcr = total_pe_oi / total_ce_oi if total_ce_oi > 0 else 0.0

        option_chain = OptionChainData(
            symbol=symbol,
            expiry=expiry,
            strike_prices=strikes,
            calls=[
                OptionData(
                    strike=c["strike"],
                    ce_price=c["ce_price"],
                    ce_oi=c["ce_oi"],
                    ce_volume=c["ce_volume"],
                    iv=c["iv"],
                    moneyness="ATM"
                    if c["strike"] == atm_strike
                    else ("ITM" if c["strike"] < underlying_price else "OTM"),
                )
                for c in processed_calls
            ],
            puts=[
                OptionData(
                    strike=p["strike"],
                    pe_price=p["pe_price"],
                    pe_oi=p["pe_oi"],
                    pe_volume=p["pe_volume"],
                    iv=p["iv"],
                    moneyness="ATM"
                    if p["strike"] == atm_strike
                    else ("ITM" if p["strike"] > underlying_price else "OTM"),
                )
                for p in processed_puts
            ],
            snapshot_timestamp=timestamp,
            underlying_price=underlying_price,
            pcr=pcr,
            atm_strike=atm_strike,
        )

        await self._trigger_option_chain(option_chain)
