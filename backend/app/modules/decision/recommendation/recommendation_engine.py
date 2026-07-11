"""Recommendation Engine."""

from typing import Dict, Any
import structlog

from backend.app.modules.decision.domain.enums import DecisionRecommendation, TradeQuality

logger = structlog.get_logger(__name__)


class RecommendationEngine:
    """Calculates final action directions, strike levels, stop-losses, and profit targets."""

    def generate_recommendation(
        self,
        evidence_score: float,
        quality: TradeQuality,
        expected_rr: float,
        opportunity: Dict[str, Any],
        market_snapshot: Dict[str, Any],
    ) -> Dict[str, Any]:
        """Resolve recommendation state details based on quality tiers and ATR offsets."""
        opp_side = str(opportunity.get("side", opportunity.get("direction", "BUY"))).upper()
        ltp = float(market_snapshot.get("LTP", 100.0))
        atr = float(market_snapshot.get("ATR", 5.0))
        
        # 1. Resolve recommendation action
        if quality == TradeQuality.REJECT or evidence_score < 60.0:
            rec_action = DecisionRecommendation.REJECT
        elif "wait" in opp_side.lower():
            rec_action = DecisionRecommendation.WAIT
        elif "sell" in opp_side or "short" in opp_side:
            rec_action = DecisionRecommendation.SELL
        else:
            rec_action = DecisionRecommendation.BUY

        # 2. Suggestions
        direction = "LONG" if rec_action == DecisionRecommendation.BUY else "SHORT"
        
        if direction == "LONG":
            entry_zone = f"{ltp - 0.2 * atr:.2f} - {ltp + 0.1 * atr:.2f}"
            stop_loss = ltp - 1.5 * atr
            target = ltp + (1.5 * atr * expected_rr)
        else:
            entry_zone = f"{ltp - 0.1 * atr:.2f} - {ltp + 0.2 * atr:.2f}"
            stop_loss = ltp + 1.5 * atr
            target = ltp - (1.5 * atr * expected_rr)

        strike = opportunity.get("option", opportunity.get("strike", "24000 CE"))
        expiry = opportunity.get("expiry", "CURRENT_WEEK")

        logger.info("recommendation_resolved", action=rec_action.value, direction=direction)

        return {
            "recommendation": rec_action,
            "direction": direction,
            "expected_holding_time": "15-45 mins",
            "expiry": expiry,
            "strike": strike,
            "entry_zone": entry_zone,
            "stop_loss_suggestion": round(stop_loss, 2),
            "target_suggestion": round(target, 2),
        }
