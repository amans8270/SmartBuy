"""AI Risk Coordinator for qualitative threat assessments."""

from typing import Literal
import structlog
from backend.app.modules.ai.decision.validators.decision_validator import LLMPrediction
from backend.app.modules.ai.risk.engines.soft_risk_engine import SoftRiskEngine
from backend.app.modules.ai.risk.engines.trade_memory import TradeMemory
from backend.app.shared.interfaces.llm_client import LLMClient

logger = structlog.get_logger(__name__)


class AICoordinator:
    """Orchestrates AI soft risk checks. Overrides decision recommendations if vetoed."""

    def __init__(self, llm_client: LLMClient, trade_memory: TradeMemory) -> None:
        self._llm_client = llm_client
        self._soft_risk_engine = SoftRiskEngine(llm_client, trade_memory)

    async def assess_risk(self, prediction: LLMPrediction, risk_context: dict) -> LLMPrediction:
        """Evaluate qualitative dangers and override to REJECT if vetoed."""
        logger.info("ai_risk_coordinator_assessment_started", symbol=risk_context.get("symbol"))

        # AI Risk only checks active recommendations (BUY/SELL)
        if prediction.action not in ["BUY", "SELL"]:
            logger.info("ai_risk_coordinator_skipping", action=prediction.action)
            return prediction

        decision = await self._soft_risk_engine.assess(prediction, risk_context)

        if decision.verdict == "VETOED":
            logger.warn(
                "ai_risk_coordinator_vetoed_trade",
                reason=decision.reason,
                original_action=prediction.action,
            )
            # Override decision to REJECT
            return LLMPrediction(
                action="REJECT",
                option_type="NONE",
                strike_logic="NONE",
                stop_loss_logic=f"Vetoed by AI Risk: {decision.reason}",
                target_logic="None",
            )

        logger.info("ai_risk_coordinator_approved_trade")
        return prediction
