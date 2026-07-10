"""Decision Department service."""

import json
from datetime import datetime
from typing import Literal
from uuid import UUID, uuid4

import structlog

from backend.app.core.config.settings import Settings
from backend.app.core.events.publisher import EventPublisher
from backend.app.core.events.repositories import DeadLetterQueueRepository
from backend.app.core.events.subscriber import EventSubscriber, handle
from backend.app.core.rabbitmq.manager import RabbitMQManager
from backend.app.core.redis.manager import RedisManager
from backend.app.modules.decision.domain.entities import TradeRecommendation
from backend.app.modules.decision.repositories.recommendation_repository import (
    RecommendationRepository,
)
from backend.app.modules.decision.services.confidence_engine import ConfidenceEngine
from backend.app.modules.decision.services.explanation_engine import ExplanationEngine
from backend.app.modules.decision.services.probability_engine import ProbabilityEngine
from backend.app.modules.market_data.repositories.option_chain_repository import (
    OptionChainRepository,
)
from backend.app.modules.research.repositories.research_repository import ResearchRepository
from backend.app.shared.events.decision import DecisionCompleted, RecommendationCreated
from backend.app.shared.events.research import ResearchCompleted

logger = structlog.get_logger(__name__)


class DecisionDepartment(EventSubscriber):
    """Processes research reports and drafts actionable trade recommendations."""

    def __init__(
        self,
        rabbitmq_manager: RabbitMQManager,
        dead_letter_repository: DeadLetterQueueRepository,
        settings: Settings,
        redis_manager: RedisManager,
        option_chain_repository: OptionChainRepository,
        research_repository: ResearchRepository,
        recommendation_repository: RecommendationRepository,
        event_publisher: EventPublisher,
    ) -> None:
        super().__init__(
            rabbitmq_manager=rabbitmq_manager,
            dead_letter_repository=dead_letter_repository,
            settings=settings,
            module="decision",
        )
        self._redis_manager = redis_manager
        self._option_chain_repository = option_chain_repository
        self._research_repository = research_repository
        self._recommendation_repository = recommendation_repository
        self._event_publisher = event_publisher

        self._probability_engine = ProbabilityEngine()
        self._confidence_engine = ConfidenceEngine()
        self._explanation_engine = ExplanationEngine()

    @handle(ResearchCompleted)
    async def on_research_completed(self, event: ResearchCompleted) -> None:
        """Handle research completion events and compute option recommendations."""
        symbol = event.symbol
        correlation_id = event.correlation_id

        logger.info(
            "research_completed_received_by_decision",
            symbol=symbol,
            correlation_id=str(correlation_id),
        )

        try:
            # 1. Fetch latest ResearchReport
            report = await self._research_repository.get(correlation_id)
            if not report:
                logger.warn("research_report_not_found", correlation_id=str(correlation_id))
                return

            if report.overall_bias == "NEUTRAL":
                # Create a WAIT recommendation
                recommendation = TradeRecommendation(
                    correlation_id=correlation_id,
                    action="WAIT",
                    symbol=symbol,
                    option_type="CE",
                    strike_price=0.0,
                    entry_price=0.0,
                    stop_loss=0.0,
                    target_1=0.0,
                    quantity=1,
                    probability_score=0.0,
                    confidence_score=0.0,
                    risk_reward_ratio=0.0,
                    reasoning="Neutral bias. Standing aside to avoid whipsaw conditions.",
                    key_factors=["Neutral overall research bias"],
                )
                await self._recommendation_repository.save(recommendation)

                # Publish DecisionCompleted
                completed_event = DecisionCompleted(
                    correlation_id=correlation_id,
                    symbol=symbol,
                    decision="WAIT",
                    confidence=0.0,
                    reasons=["Overall research bias is neutral"],
                )
                await self._event_publisher.publish(completed_event)
                logger.info("decision_wait_published", correlation_id=str(correlation_id))
                return

            # BULLISH -> CE, BEARISH -> PE
            option_type: Literal["CE", "PE"] = "CE" if report.overall_bias == "BULLISH" else "PE"

            # 2. Strike Selection Logic (ATM)
            chain = await self._option_chain_repository.get_latest(symbol)
            underlying_price = chain.underlying_price if chain else 24000.0

            # Step determination: Nifty = 50, others = 100
            step = 50 if "NIFTY" in symbol.upper() and "BANK" not in symbol.upper() else 100
            atm_strike = float(round(underlying_price / step) * step)

            # Get entry premium price
            atm_price = 150.0  # default fallback
            if chain:
                contracts = chain.calls if option_type == "CE" else chain.puts
                for c in contracts:
                    if c.strike == atm_strike:
                        atm_price = c.ce_price if option_type == "CE" else c.pe_price
                        break

            # 3. Stop Loss and Target calculations
            atr_value = 20.0
            redis_client = self._redis_manager.client
            # Fetch ATR from indicators cache
            atr_key = f"indicator:{symbol.upper()}:1M:ATR"
            cached_atr = await redis_client.get(atr_key)
            if cached_atr:
                try:
                    atr_value = float(json.loads(cached_atr).get("value", 20.0))
                except Exception:
                    pass

            stop_loss = atm_price - (1.5 * atr_value)
            risk = atm_price - stop_loss
            target_1 = atm_price + (1.5 * risk)

            # 4. Run probability and explanations engines
            # CONNECTION POINT: Before finalizing, query Redis mentor:context:today:{date} to see if
            # the user's Mentor AI bias aligns with the AI's bias, potentially adjusting the final confidence score.
            probability = self._probability_engine.calculate_probability(report, "BUY", option_type)
            confidence = self._confidence_engine.calculate_confidence(report)
            reasoning = self._explanation_engine.generate_reasoning(
                report=report,
                symbol=symbol,
                option_type=option_type,
                strike_price=atm_strike,
                stop_loss=stop_loss,
            )

            recommendation = TradeRecommendation(
                correlation_id=correlation_id,
                action="BUY",
                symbol=symbol,
                option_type=option_type,
                strike_price=atm_strike,
                entry_price=atm_price,
                stop_loss=stop_loss,
                target_1=target_1,
                quantity=1,
                probability_score=probability,
                confidence_score=confidence,
                risk_reward_ratio=1.5,
                reasoning=reasoning,
                key_factors=report.supporting_evidence,
            )

            await self._recommendation_repository.save(recommendation)

            # 5. Publish events
            rec_event = RecommendationCreated(
                correlation_id=correlation_id,
                symbol=symbol,
                direction="BUY_" + option_type,
                entry_price=atm_price,
                stop_loss=stop_loss,
                target_price=target_1,
                confidence=confidence,
                reason=reasoning,
            )
            await self._event_publisher.publish(rec_event)

            completed_event = DecisionCompleted(
                correlation_id=correlation_id,
                symbol=symbol,
                decision="BUY_" + option_type,
                confidence=confidence,
                reasons=report.supporting_evidence,
            )
            await self._event_publisher.publish(completed_event)

            logger.info(
                "decision_recommendation_published",
                correlation_id=str(correlation_id),
                option_type=option_type,
                strike=atm_strike,
                entry=atm_price,
                sl=stop_loss,
                target=target_1,
            )

        except Exception as exc:
            logger.error("decision_processing_failed", correlation_id=str(correlation_id), error=str(exc))
            raise
