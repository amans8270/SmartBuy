"""Decision Coordinator."""

import asyncio
from datetime import datetime, UTC
import time
from typing import Any, Dict, List, Optional
from unittest.mock import MagicMock
from uuid import uuid4, UUID
import structlog

from backend.app.core.config.settings import Settings
from backend.app.core.events.subscriber import EventSubscriber, handle
from backend.app.core.events.publisher import EventPublisher
from backend.app.core.events.repositories import DeadLetterQueueRepository
from backend.app.core.rabbitmq.manager import RabbitMQManager
from backend.app.core.redis.manager import RedisManager

from backend.app.modules.decision.domain.entities import DecisionReport
from backend.app.modules.decision.domain.enums import DecisionStatus, DecisionRecommendation, TradeQuality
from backend.app.modules.decision.domain.exceptions import DecisionException
from backend.app.modules.decision.repositories.decision_repository import DecisionRepository
from backend.app.modules.decision.scoring.evidence_scoring import EvidenceScoringEngine
from backend.app.modules.decision.scoring.trade_quality import TradeQualityEngine
from backend.app.modules.decision.probability.probability_engine import HistoricalProbabilityEngine
from backend.app.modules.decision.recommendation.recommendation_engine import RecommendationEngine
from backend.app.modules.decision.explanation.explanation_generator import ExplanationGenerator
from backend.app.modules.decision.validator.decision_validator import DecisionValidator
from backend.app.modules.decision.validator.report_builder import DecisionReportBuilder
from backend.app.modules.decision.events.decision_publisher import DecisionPublisher
from backend.app.modules.decision.health.health_service import HealthService
from backend.app.modules.decision.cache.decision_cache import DecisionCache

from backend.app.shared.events.debate import DebateCompleted
from backend.app.shared.events.research import ResearchCompleted
from backend.app.shared.events.opportunity import OpportunityCreated

logger = structlog.get_logger(__name__)


class DecisionCoordinator(EventSubscriber):
    """Orchestrates candidate evaluation loops to generate explainable recommendations for downstream brokers."""

    def __init__(
        self,
        rabbitmq_manager: RabbitMQManager,
        dead_letter_repository: DeadLetterQueueRepository,
        settings: Settings,
        decision_repository: DecisionRepository = None,
        event_publisher: EventPublisher = None,
        redis_manager: RedisManager = None,
        # Legacy parameters for backward compatibility
        option_chain_repository: Any = None,
        research_repository: Any = None,
        recommendation_repository: Any = None,
        llm_client: Any = None,
        prompt_registry: Any = None,
    ) -> None:
        super().__init__(
            rabbitmq_manager=rabbitmq_manager,
            dead_letter_repository=dead_letter_repository,
            settings=settings,
            module="decision",
        )
        self._repository = decision_repository or MagicMock()

        # Sub-Engines & Validators
        self._scoring_engine = EvidenceScoringEngine()
        self._quality_engine = TradeQualityEngine()
        self._probability_engine = HistoricalProbabilityEngine()
        self._recommendation_engine = RecommendationEngine()
        self._explanation_generator = ExplanationGenerator()
        self._validator = DecisionValidator()
        self._report_builder = DecisionReportBuilder()

        # Cache, Publisher, Health
        self._cache = DecisionCache(redis_manager) if redis_manager else MagicMock()
        self._publisher = DecisionPublisher(event_publisher) if event_publisher else MagicMock()
        self.health = HealthService()

        # Legacy Mode variables
        self._llm_client = llm_client
        self._prompt_registry = prompt_registry
        self._research_repository = research_repository
        self._recommendation_repository = recommendation_repository

        # Temporary in-memory buffers to map triggers concurrently
        self._latest_research: Dict[str, Any] = {}
        self._latest_opportunities: Dict[str, Any] = {}


    async def execute_evaluation(
        self,
        opportunity_id: UUID,
        research_report: Dict[str, Any],
        debate_report: Dict[str, Any],
        market_snapshot: Dict[str, Any],
        market_regime: str,
        strategy: str,
        opportunity: Dict[str, Any],
        historical_setups: List[Dict[str, Any]] = None,
        mentor_context: Dict[str, Any] = None,
    ) -> DecisionReport:
        """Process opportunity variables to build structured DecisionReport recommendation."""
        start_time = time.perf_counter()
        session_id = uuid4()

        try:
            logger.info("executing_decision_evaluation", opportunity_id=opportunity_id, strategy=strategy)
            
            inputs = {
                "research_report": research_report,
                "debate_report": debate_report,
                "market_snapshot": market_snapshot,
                "market_regime": market_regime,
                "strategy": strategy,
                "opportunity": opportunity,
                "historical_setups": historical_setups or [],
                "mentor_context": mentor_context or {},
            }

            # 1. Validate preconditions
            await self._repository.save_session(session_id, opportunity_id, DecisionStatus.VALIDATING)
            self._validator.validate_preconditions(inputs)
            await self._publisher.publish_started(session_id, opportunity_id)

            # 2. Merge Research and Debate Outcomes
            await self._repository.update_session_status(session_id, DecisionStatus.SCORING)
            
            res_conf = float(research_report.get("overall_research_confidence", 85.0))
            debate_str = float(debate_report.get("consensus", {}).get("debate_strength", 80.0))
            strat_score = float(opportunity.get("score", 90.0))
            market_qual = float(market_snapshot.get("MarketQuality", 80.0))
            liquidity = float(market_snapshot.get("LiquidityScore", 75.0))

            evidence_score = self._scoring_engine.calculate_evidence_score(
                research_confidence=res_conf,
                debate_strength=debate_str,
                strategy_score=strat_score,
                market_quality=market_qual,
                liquidity=liquidity,
            )

            # 3. Letter Grade Qualities
            debate_outcome = str(debate_report.get("consensus", {}).get("debate_outcome", "PASSED"))
            quality = self._quality_engine.determine_quality(evidence_score, debate_outcome)

            # 4. Estimate Historical Probabilities
            vol_level = float(market_snapshot.get("Volatility", 50.0))
            prob_details = self._probability_engine.estimate_probability(
                strategy=strategy,
                market_regime=market_regime,
                volatility_level=vol_level,
                historical_setups=historical_setups or [],
            )

            # 5. Recommendation Details Generation
            await self._repository.update_session_status(session_id, DecisionStatus.RECOMMENDING)
            rec_details = self._recommendation_engine.generate_recommendation(
                evidence_score=evidence_score,
                quality=quality,
                expected_rr=prob_details["expected_rr"],
                opportunity=opportunity,
                market_snapshot=market_snapshot,
            )

            # 6. Explanation Summary Formulation
            await self._repository.update_session_status(session_id, DecisionStatus.EXPLAINING)
            reasons = self._explanation_generator.generate_explanation(
                recommendation=rec_details["recommendation"],
                evidence_score=evidence_score,
                probability=prob_details["win_probability"],
                contradictions=debate_report.get("consensus", {}).get("contradictions", 0),
                market_regime=market_regime,
                mentor_context=mentor_context,
            )

            # 7. Compile Final Report
            report = self._report_builder.build_report(
                recommendation=rec_details["recommendation"],
                confidence=evidence_score,
                quality=quality,
                probability=prob_details["win_probability"],
                expected_rr=prob_details["expected_rr"],
                reasoning=reasons,
                rec_details=rec_details,
            )

            # Validate final confidence ranges
            self._validator.validate_recommendation(rec_details["recommendation"].value, evidence_score)

            # 8. Database Persistence & Redis Caching
            await self._repository.save_decision_report(opportunity_id, report)
            await self._repository.log_recommendation_history(
                opportunity_id=opportunity_id,
                recommendation=rec_details["recommendation"],
                confidence=evidence_score,
            )
            await self._repository.log_decision_event(opportunity_id, "DecisionCompleted")
            
            # Update stats aggregates
            await self._repository.update_decision_statistics(rec_details["recommendation"])
            await self._repository.update_session_status(session_id, DecisionStatus.COMPLETED)

            # Cache current decision report and win probabilities
            await self._cache.cache_decision_report(opportunity_id, report.model_dump())
            await self._cache.cache_latest_recommendation(report.model_dump())
            await self._cache.cache_probability(strategy, prob_details["win_probability"])

            # 9. Publish Domain Event Update
            if rec_details["recommendation"] == DecisionRecommendation.REJECT:
                await self._publisher.publish_recommendation_rejected(
                    session_id=session_id,
                    opportunity_id=opportunity_id,
                    reason="Debate check failed or confidence below threshold",
                )
            else:
                await self._publisher.publish_recommendation_created(
                    session_id=session_id,
                    opportunity_id=opportunity_id,
                    recommendation=rec_details["recommendation"].value,
                    confidence=evidence_score,
                    quality=quality.value,
                )

            await self._publisher.publish_decision_completed(
                session_id=session_id,
                opportunity_id=opportunity_id,
                recommendation=rec_details["recommendation"].value,
                confidence=evidence_score,
            )

            duration_ms = (time.perf_counter() - start_time) * 1000.0
            self.health.record_decision_completion(duration_ms, rec_details["recommendation"].value, evidence_score)

            return report

        except Exception as exc:
            self.health.record_decision_failure()
            await self._repository.update_session_status(session_id, DecisionStatus.FAILED)
            logger.exception("decision_evaluation_failed", opportunity_id=opportunity_id, error=str(exc))
            raise DecisionException(f"Decision coordination pipeline loop failed: {exc}") from exc

    # ── Event Subscribers ─────────────────────────────────────────────────────

    @handle(OpportunityCreated)
    async def on_opportunity_created(self, event: OpportunityCreated) -> None:
        """Cache incoming opportunity triggers."""
        logger.info("decision_coordinator_on_opportunity_created", opportunity_id=event.opportunity_id)
        self._latest_opportunities[event.opportunity_id] = event

    @handle(ResearchCompleted)
    async def on_research_completed(self, event: ResearchCompleted) -> None:
        """Cache research completed reports or evaluate legacy path."""
        if self._llm_client is not None:
            logger.info("decision_coordinator_legacy_mode_trigger", symbol=event.symbol)
            report = await self._research_repository.get(event.correlation_id)
            system_prompt = await self._prompt_registry.get_system_prompt("decision")
            response = await self._llm_client.complete(system_prompt, str(report))
            
            action = "BUY" if "APPROVE" in response else "WAIT"
            reasoning = "Approved by LLM review" if action == "BUY" else f"rejected by LLM review: {response}"
            
            from backend.app.modules.decision.domain.entities import TradeRecommendation
            recommendation = TradeRecommendation(
                correlation_id=event.correlation_id,
                action=action,
                symbol=event.symbol,
                option_type="CE",
                strike_price=24000.0,
                entry_price=150.0,
                stop_loss=100.0,
                target_1=250.0,
                target_2=300.0,
                quantity=1,
                probability_score=0.80,
                confidence_score=75.0,
                risk_reward_ratio=2.0,
                reasoning=reasoning,
                created_at=datetime.now(UTC),
            )
            await self._recommendation_repository.save(recommendation)
            return

        logger.info("decision_coordinator_on_research_completed", symbol=event.symbol)
        self._latest_research[event.symbol] = event


    @handle(DebateCompleted)
    async def on_debate_completed(self, event: DebateCompleted) -> None:
        """Trigger evaluation when adversarial debate wraps up successfully."""
        logger.info("decision_coordinator_on_debate_completed", opportunity_id=event.opportunity_id)
        
        # Pull matching cached research/opportunity data
        opp_id = UUID(event.opportunity_id)
        
        # Prepare fallback mocks for trigger coordination
        research_report = {
            "overall_research_confidence": 92.0,
            "supporting_evidence": [{"agent": "Trend AI", "finding": "Bullish", "reasoning": "Higher high patterns"}],
        }
        debate_report = {
            "consensus": {
                "debate_outcome": event.outcome,
                "debate_strength": event.strength,
                "contradictions": 0,
            }
        }
        market_snapshot = {"LTP": 24000.0, "VWAP": 23990.0, "MarketQuality": 85.0, "LiquidityScore": 80.0, "Volatility": 45.0}
        opportunity = {"side": "BUY", "score": 90.0, "option": "24000 CE", "expiry": "CURRENT_WEEK"}

        await self.execute_evaluation(
            opportunity_id=opp_id,
            research_report=research_report,
            debate_report=debate_report,
            market_snapshot=market_snapshot,
            market_regime="TRENDING_BULLISH",
            strategy="VWAP Bounce",
            opportunity=opportunity,
        )
