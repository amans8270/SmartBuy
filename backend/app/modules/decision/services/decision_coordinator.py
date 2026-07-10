"""Decision Coordinator orchestrating trade recommendations and LLM validation."""

import json
from datetime import datetime
from typing import Literal, Optional
from uuid import UUID, uuid4
import structlog

from backend.app.core.config.settings import Settings
from backend.app.core.events.publisher import EventPublisher
from backend.app.core.events.repositories import DeadLetterQueueRepository
from backend.app.core.events.subscriber import EventSubscriber, handle
from backend.app.core.rabbitmq.manager import RabbitMQManager
from backend.app.core.redis.manager import RedisManager
from backend.app.modules.decision.domain.entities import TradeRecommendation
from backend.app.modules.decision.repositories.recommendation_repository import RecommendationRepository
from backend.app.modules.decision.services.confidence_engine import ConfidenceEngine
from backend.app.modules.decision.services.explanation_engine import ExplanationEngine
from backend.app.modules.decision.services.probability_engine import ProbabilityEngine
from backend.app.modules.decision.services.prompt_registry import PromptRegistry
from backend.app.modules.market_data.repositories.option_chain_repository import OptionChainRepository
from backend.app.modules.research.repositories.research_repository import ResearchRepository
from backend.app.shared.events.decision import DecisionCompleted, RecommendationCreated
from backend.app.shared.events.research import ResearchCompleted
from backend.app.shared.interfaces.llm_client import LLMClient

logger = structlog.get_logger(__name__)


class DecisionCoordinator(EventSubscriber):
    """Orchestrates decision-making and runs LLM evaluations with dynamic prompt adjustments."""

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
        llm_client: LLMClient,
        prompt_registry: PromptRegistry,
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
        self._llm_client = llm_client
        self._prompt_registry = prompt_registry

        # Engines
        self._probability_engine = ProbabilityEngine()
        self._confidence_engine = ConfidenceEngine()
        self._explanation_engine = ExplanationEngine()

    @handle(ResearchCompleted)
    async def on_research_completed(self, event: ResearchCompleted) -> None:
        """Handle research completion events, draft recommendation, and run LLM check."""
        symbol = event.symbol
        correlation_id = event.correlation_id

        logger.info(
            "decision_coordinator_received_research",
            symbol=symbol,
            correlation_id=str(correlation_id),
        )

        try:
            # 1. Fetch research report
            report = await self._research_repository.get(correlation_id)
            if not report:
                logger.warn("decision_coordinator_report_not_found", correlation_id=str(correlation_id))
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
                    reasoning="Neutral bias. Standing aside.",
                    key_factors=["Neutral overall research bias"],
                )
                await self._recommendation_repository.save(recommendation)

                completed_event = DecisionCompleted(
                    correlation_id=correlation_id,
                    symbol=symbol,
                    decision="WAIT",
                    confidence=0.0,
                    reasons=["Overall research bias is neutral"],
                )
                await self._event_publisher.publish(completed_event)
                return

            # ATM Option pricing calculations (same as DecisionDepartment)
            option_type: Literal["CE", "PE"] = "CE" if report.overall_bias == "BULLISH" else "PE"
            chain = await self._option_chain_repository.get_latest(symbol)
            underlying_price = chain.underlying_price if chain else 24000.0

            step = 50 if "NIFTY" in symbol.upper() and "BANK" not in symbol.upper() else 100
            atm_strike = float(round(underlying_price / step) * step)

            atm_price = 150.0
            if chain:
                contracts = chain.calls if option_type == "CE" else chain.puts
                for c in contracts:
                    if c.strike == atm_strike:
                        atm_price = c.ce_price if option_type == "CE" else c.pe_price
                        break

            atr_value = 20.0
            redis_client = self._redis_manager.client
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

            probability = self._probability_engine.calculate_probability(report, "BUY", option_type)
            confidence = self._confidence_engine.calculate_confidence(report)
            base_reasoning = self._explanation_engine.generate_reasoning(
                report=report,
                symbol=symbol,
                option_type=option_type,
                strike_price=atm_strike,
                stop_loss=stop_loss,
            )

            # 2. LLM Validation with Dynamic Prompt Adjustments
            mentor_context = await self.fetch_mentor_context()
            system_prompt = await self._prompt_registry.get_system_prompt("decision")
            user_prompt = (
                f"Trade Recommendation Draft:\n"
                f"- Symbol: {symbol}\n"
                f"- Direction: BUY_{option_type}\n"
                f"- Strike: {atm_strike:.0f}\n"
                f"- Entry Premium: {atm_price:.2f}\n"
                f"- Target 1: {target_1:.2f}\n"
                f"- Stop Loss: {stop_loss:.2f}\n"
                f"- Base Reasoning: {base_reasoning}\n\n"
                f"Mentor Context (Session Memory):\n{mentor_context}\n\n"
                f"Please review this trade recommendation. If you decide to heavily discount the trade "
                f"due to the TrendAI agent's low accuracy and bullish bias, respond with REJECT. Otherwise, "
                f"respond with APPROVE. Provide a brief explanation."
            )

            llm_response = await self._llm_client.complete(system_prompt, user_prompt)
            logger.info("decision_coordinator_llm_response", raw=llm_response, correlation_id=str(correlation_id))

            final_action = "BUY"
            final_reasoning = base_reasoning

            # Check if LLM rejected the trade
            if "REJECT" in llm_response.upper():
                final_action = "WAIT"
                final_reasoning = f"Trade rejected by LLM review: {llm_response}"
                confidence = max(0.0, confidence - 30.0)  # Reduce confidence
                logger.warn("decision_coordinator_rejected_by_llm", correlation_id=str(correlation_id))

            # 3. Save recommendation
            recommendation = TradeRecommendation(
                correlation_id=correlation_id,
                action=final_action,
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
                reasoning=final_reasoning,
                key_factors=report.supporting_evidence,
            )
            await self._recommendation_repository.save(recommendation)

            # 4. Publish RecommendationCreated
            rec_event = RecommendationCreated(
                correlation_id=correlation_id,
                symbol=symbol,
                direction=f"{final_action}_{option_type}" if final_action == "BUY" else "WAIT",
                entry_price=atm_price if final_action == "BUY" else 0.0,
                stop_loss=stop_loss if final_action == "BUY" else 0.0,
                target_price=target_1 if final_action == "BUY" else 0.0,
                confidence=confidence,
                reason=final_reasoning,
            )
            await self._event_publisher.publish(rec_event)

            # 5. Publish DecisionCompleted
            completed_event = DecisionCompleted(
                correlation_id=correlation_id,
                symbol=symbol,
                decision=f"{final_action}_{option_type}" if final_action == "BUY" else "WAIT",
                confidence=confidence,
                reasons=[final_reasoning] + report.supporting_evidence,
            )
            await self._event_publisher.publish(completed_event)

        except Exception as exc:
            logger.error("decision_coordinator_failed", correlation_id=str(correlation_id), error=str(exc))
            raise

    async def fetch_mentor_context(self) -> dict:
        """Fetch the current user mentor context from Redis (SessionMemory)."""
        redis_client = self._redis_manager.client
        try:
            latest = await redis_client.get("mentor:context:latest")
            if latest:
                return json.loads(latest)
        except Exception as exc:
            logger.warn("decision_coordinator_redis_mentor_lookup_failed", error=str(exc))
        return {}
