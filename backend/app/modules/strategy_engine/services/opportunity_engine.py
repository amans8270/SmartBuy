"""Trade Opportunity Engine."""

from datetime import datetime, timezone
from uuid import uuid4
from typing import List, Dict, Optional
import structlog

from backend.app.modules.strategy_engine.domain.entities import StrategyRanking, TradeOpportunity
from backend.app.modules.market_data.services.market_data_service import MarketDataService

logger = structlog.get_logger(__name__)


class TradeOpportunityEngine:
    """Scans live market structure and option chains to construct concrete TradeOpportunity candidates from ranked strategies."""

    def __init__(self, market_data_service: MarketDataService) -> None:
        self._market_data_service = market_data_service

    async def scan_opportunities(
        self,
        symbol: str,
        timeframe: str,
        rankings: List[StrategyRanking],
        market_data: Dict[str, float],
    ) -> List[TradeOpportunity]:
        """Scan NIFTY/BANKNIFTY option chain and technical lines to identify matching trade candidates."""
        opportunities = []

        if not rankings:
            return opportunities

        # Fetch option chain for pricing & strike strike-matching
        option_chain = None
        try:
            option_chain = await self._market_data_service.get_option_chain(symbol)
        except Exception:
            pass

        underlying_price = market_data.get("LTP", 100.0)
        if option_chain and option_chain.underlying_price:
            underlying_price = option_chain.underlying_price

        # Strike selection: ATM (At-the-money) option as candidate
        # Round underlying to nearest 50/100 points
        strike = round(underlying_price / 100.0) * 100.0

        # Scan for each eligible, ranked strategy
        for r in rankings:
            opportunity_id = uuid4()
            timestamp = datetime.now(timezone.utc)

            # Determine option type bias: Bullish/Buy -> CE (Call Option); Bearish/Sell -> PE (Put Option)
            option_type = "CE"
            if "REVERSAL" in r.strategy.upper() or "BEARISH" in r.strategy.upper() or "FADE" in r.strategy.upper():
                option_type = "PE"

            opportunity_type = f"{symbol} {int(strike)} {option_type} {r.strategy} Candidate"

            # Setup stop loss and target based on ATR or percent
            # e.g., 20% stop loss, 40% target
            entry_price = 100.0  # Fallback default option price
            if option_chain:
                # Find matching strike contract price
                contracts = option_chain.calls if option_type == "CE" else option_chain.puts
                for c in contracts:
                    if abs(c.strike - strike) < 10.0:
                        # Match! Use its last price
                        entry_price = c.last_price if c.last_price > 0.0 else entry_price
                        break

            stop_loss = entry_price * 0.8
            target = entry_price * 1.3

            opp = TradeOpportunity(
                opportunity_id=opportunity_id,
                strategy_id=r.strategy_id,
                strategy_name=r.strategy,
                symbol=symbol,
                timeframe=timeframe,
                opportunity_type=opportunity_type,
                entry_price=entry_price,
                stop_loss=stop_loss,
                target=target,
                confidence=r.score,
                timestamp=timestamp,
            )
            opportunities.append(opp)
            
            logger.info("opportunity_candidate_generated", type=opportunity_type, id=str(opportunity_id))

        return opportunities
