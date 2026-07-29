"""MarketDataService implementation."""

from datetime import UTC, datetime
import structlog
from backend.app.modules.broker.adapters.upstox_rest_client import UpstoxRestClient
from backend.app.modules.broker.domain.entities import (
    HistoricalCandle,
    MarketQuote,
    OptionChain,
    OptionContract,
)

logger = structlog.get_logger(__name__)


class MarketDataService:
    """Retrieves option chains, instrument quotes, and historical bars from Upstox REST API."""

    def __init__(self, rest_client: UpstoxRestClient) -> None:
        self._rest_client = rest_client

    async def get_option_chain(self, symbol: str, expiry: str) -> OptionChain:
        """Fetch option contracts for a symbol and expiry."""
        params = {"instrument_key": symbol, "expiry_date": expiry}
        res = await self._rest_client.analytics_request("GET", "option/chain", params=params)
        data = res.get("data", [])
        
        contracts = []
        underlying_price = 0.0
        
        for contract in data:
            # Detect underlying spot price from payload if available
            underlying_price = float(contract.get("underlying_key_price", underlying_price))
            
            md = contract.get("market_data", {})
            contracts.append(
                OptionContract(
                    symbol=contract.get("instrument_key", ""),
                    strike_price=float(contract.get("strike_price", 0.0)),
                    option_type=contract.get("option_type", "").upper(),
                    bid_price=float(md.get("bid_price", 0.0) or md.get("bid", 0.0)),
                    ask_price=float(md.get("ask_price", 0.0) or md.get("ask", 0.0)),
                    ltp=float(md.get("ltp", 0.0)),
                )
            )
            
        return OptionChain(
            underlying_symbol=symbol,
            underlying_price=underlying_price,
            contracts=contracts,
        )

    async def get_market_quote(self, symbol: str) -> MarketQuote:
        """Fetch market depth/LTP quotes from Upstox API."""
        res = await self._rest_client.analytics_request("GET", "market-quote/quotes", params={"symbol": symbol})
        
        # Upstox returns keys mapping symbol name to details
        data_map = res.get("data", {})
        if symbol not in data_map:
            # Try to get first element if symbol differs in casing or prefix
            if data_map:
                symbol_key = list(data_map.keys())[0]
                quote_data = data_map[symbol_key]
            else:
                quote_data = {}
        else:
            quote_data = data_map[symbol]
            
        ohlc = quote_data.get("ohlc", {})
        
        # Parse timestamp from string safely
        timestamp_str = quote_data.get("timestamp")
        if timestamp_str:
            try:
                timestamp = datetime.fromisoformat(timestamp_str)
            except Exception:
                timestamp = datetime.now(UTC)
        else:
            timestamp = datetime.now(UTC)
            
        return MarketQuote(
            symbol=symbol,
            last_price=float(quote_data.get("last_price", 0.0)),
            volume=int(quote_data.get("volume", 0)),
            open=float(ohlc.get("open", 0.0)),
            high=float(ohlc.get("high", 0.0)),
            low=float(ohlc.get("low", 0.0)),
            close=float(ohlc.get("close", 0.0)),
            timestamp=timestamp,
        )

    async def get_historical_candles(
        self, symbol: str, interval: str = "1minute"
    ) -> list[HistoricalCandle]:
        """Fetch historical bar candles from Upstox API."""
        # Upstox historical candles URL structure: /historical-candle/{symbol}/{interval}/{to_date}/{from_date}
        # In this implementation, let's request the standard endpoint
        path = f"historical-candle/{symbol}/{interval}"
        res = await self._rest_client.analytics_request("GET", path)
        
        candles_list = res.get("data", {}).get("candles", [])
        
        results = []
        for c in candles_list:
            # Upstox returns a list: [timestamp_str, open, high, low, close, volume, open_interest]
            if len(c) >= 6:
                try:
                    dt = datetime.fromisoformat(c[0])
                except Exception:
                    dt = datetime.now(UTC)
                    
                results.append(
                    HistoricalCandle(
                        timestamp=dt,
                        open=float(c[1]),
                        high=float(c[2]),
                        low=float(c[3]),
                        close=float(c[4]),
                        volume=int(c[5]),
                    )
                )
        return results
