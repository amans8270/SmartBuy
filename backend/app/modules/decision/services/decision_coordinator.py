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

from backend.app.modules.decision.domain.entities import DecisionReport, TradeRecommendation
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
        debate_repository: Any = None,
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
        self._event_publisher = event_publisher
        self.health = HealthService()

        # Legacy Mode variables
        self._llm_client = llm_client
        self._prompt_registry = prompt_registry
        self._research_repository = research_repository
        self._recommendation_repository = recommendation_repository
        self._debate_repository = debate_repository
        self._option_chain_repository = option_chain_repository

        # Temporary in-memory buffers to map triggers concurrently
        self._latest_research: Dict[str, Any] = {}
        self._latest_opportunities: Dict[str, Any] = {}
        self._latest_by_correlation: Dict[str, Dict[str, Any]] = {}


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

            correlation_id = opportunity_id
            # 1. Validate preconditions
            await self._repository.save_session(session_id, opportunity_id, DecisionStatus.VALIDATING)
            self._validator.validate_preconditions(inputs)
            await self._publisher.publish_started(
                session_id, opportunity_id, correlation_id=correlation_id
            )

            # 2. Merge Research and Debate Outcomes
            await self._repository.update_session_status(session_id, DecisionStatus.SCORING)

            res_conf = float(research_report.get("overall_research_confidence", 0.0) or 0.0)
            consensus = debate_report.get("consensus") or {}
            debate_str = float(consensus.get("debate_strength", 0.0) or 0.0)
            strat_score = float(opportunity.get("score", 0.0) or 0.0)
            market_qual = float(market_snapshot.get("MarketQuality", market_snapshot.get("market_quality", 50.0)) or 50.0)
            liquidity = float(market_snapshot.get("LiquidityScore", market_snapshot.get("liquidity_score", 50.0)) or 50.0)

            evidence_score = self._scoring_engine.calculate_evidence_score(
                research_confidence=res_conf,
                debate_strength=debate_str,
                strategy_score=strat_score,
                market_quality=market_qual,
                liquidity=liquidity,
            )

            # 3. Letter Grade Qualities
            debate_outcome = str(consensus.get("debate_outcome", event_outcome_default(debate_report)))
            quality = self._quality_engine.determine_quality(evidence_score, debate_outcome)

            # Hard reject failed debates
            if str(debate_outcome).upper() in {"FAILED", "REJECT", "REJECTED", "NO_CONSENSUS"}:
                quality = TradeQuality.REJECT
                evidence_score = min(evidence_score, 40.0)

            # 4. Estimate Historical Probabilities
            vol_level = float(market_snapshot.get("Volatility", market_snapshot.get("volatility", 50.0)) or 50.0)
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
                contradictions=int(consensus.get("contradictions", 0) or 0),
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

            # Persist TradeRecommendation for Risk / Approval / Execution
            if self._recommendation_repository is not None:
                trade_rec = self._build_trade_recommendation(
                    correlation_id=correlation_id,
                    report=report,
                    rec_details=rec_details,
                    opportunity=opportunity,
                    market_snapshot=market_snapshot,
                    evidence_score=evidence_score,
                    prob_details=prob_details,
                    reasons=reasons,
                )
                await self._recommendation_repository.save(trade_rec)

            # Update stats aggregates
            await self._repository.update_decision_statistics(rec_details["recommendation"])
            await self._repository.update_session_status(session_id, DecisionStatus.COMPLETED)

            # Cache current decision report and win probabilities
            await self._cache.cache_decision_report(opportunity_id, report.model_dump())
            await self._cache.cache_latest_recommendation(report.model_dump())
            await self._cache.cache_probability(strategy, prob_details["win_probability"])

            # 9. Publish Domain Event Update (stable correlation_id = opportunity_id)
            if rec_details["recommendation"] == DecisionRecommendation.REJECT:
                await self._publisher.publish_recommendation_rejected(
                    session_id=session_id,
                    opportunity_id=opportunity_id,
                    reason="Debate check failed or confidence below threshold",
                    correlation_id=correlation_id,
                )
            else:
                await self._publisher.publish_recommendation_created(
                    session_id=session_id,
                    opportunity_id=opportunity_id,
                    recommendation=rec_details["recommendation"].value,
                    confidence=evidence_score,
                    quality=quality.value,
                    correlation_id=correlation_id,
                )

            await self._publisher.publish_decision_completed(
                session_id=session_id,
                opportunity_id=opportunity_id,
                recommendation=rec_details["recommendation"].value,
                confidence=evidence_score,
                correlation_id=correlation_id,
            )

            duration_ms = (time.perf_counter() - start_time) * 1000.0
            self.health.record_decision_completion(duration_ms, rec_details["recommendation"].value, evidence_score)

            return report

        except Exception as exc:
            self.health.record_decision_failure()
            await self._repository.update_session_status(session_id, DecisionStatus.FAILED)
            logger.exception("decision_evaluation_failed", opportunity_id=opportunity_id, error=str(exc))
            raise DecisionException(f"Decision coordination pipeline loop failed: {exc}") from exc

    def _build_trade_recommendation(
        self,
        *,
        correlation_id: UUID,
        report: DecisionReport,
        rec_details: Dict[str, Any],
        opportunity: Dict[str, Any],
        market_snapshot: Dict[str, Any],
        evidence_score: float,
        prob_details: Dict[str, Any],
        reasons: List[str],
    ) -> TradeRecommendation:
        """Map DecisionReport into the TradeRecommendation Risk expects."""
        action = rec_details["recommendation"].value
        if action == DecisionRecommendation.BUY.value:
            action_str = "BUY"
        elif action == DecisionRecommendation.SELL.value:
            action_str = "SELL"
        elif action == DecisionRecommendation.WAIT.value:
            action_str = "WAIT"
        else:
            action_str = "WAIT"

        strike_raw = str(rec_details.get("strike") or opportunity.get("option") or opportunity.get("strike") or "0")
        option_type = "CE"
        strike_price = 0.0
        upper = strike_raw.upper()
        if "PE" in upper:
            option_type = "PE"
        elif "CE" in upper:
            option_type = "CE"
        digits = "".join(ch if ch.isdigit() or ch == "." else " " for ch in strike_raw).split()
        if digits:
            try:
                strike_price = float(digits[0])
            except ValueError:
                strike_price = 0.0

        entry = float(
            opportunity.get("entry_price")
            or market_snapshot.get("LTP")
            or market_snapshot.get("ltp")
            or market_snapshot.get("premium")
            or 0.0
        )
        stop_loss = float(rec_details.get("stop_loss_suggestion") or report.stop_loss_suggestion or 0.0)
        target_1 = float(rec_details.get("target_suggestion") or report.target_suggestion or 0.0)
        # Options long: ensure SL is below entry
        if entry > 0 and stop_loss >= entry and action_str == "BUY":
            stop_loss = round(entry * 0.85, 2)
        if entry > 0 and target_1 <= entry and action_str == "BUY":
            target_1 = round(entry * 1.20, 2)

        rr = float(prob_details.get("expected_rr") or report.expected_rr or 0.0)
        if entry > 0 and stop_loss > 0 and abs(entry - stop_loss) > 0:
            rr = max(rr, abs(target_1 - entry) / abs(entry - stop_loss))

        symbol = str(
            opportunity.get("symbol")
            or market_snapshot.get("symbol")
            or opportunity.get("underlying")
            or "NIFTY"
        )

        return TradeRecommendation(
            correlation_id=correlation_id,
            action=action_str if action_str != "SELL" else "BUY",  # options: buy PE/CE
            symbol=symbol,
            option_type=option_type,
            strike_price=strike_price,
            entry_price=entry,
            stop_loss=stop_loss,
            target_1=target_1,
            target_2=round(target_1 * 1.25, 2) if target_1 else 0.0,
            quantity=int(opportunity.get("quantity") or 0) or 0,
            probability_score=float(prob_details.get("win_probability") or report.probability or 0.0),
            confidence_score=float(evidence_score),
            risk_reward_ratio=float(rr),
            reasoning="; ".join(reasons) if isinstance(reasons, list) else str(reasons),
            key_factors=list(reasons) if isinstance(reasons, list) else [],
            created_at=datetime.now(UTC),
        )

    # ── Event Subscribers ─────────────────────────────────────────────────────

    @handle(OpportunityCreated)
    async def on_opportunity_created(self, event: OpportunityCreated) -> None:
        """Cache incoming opportunity triggers."""
        opp_id = getattr(event, "opportunity_id", None) or str(event.correlation_id)
        logger.info("decision_coordinator_on_opportunity_created", opportunity_id=opp_id)
        self._latest_opportunities[str(opp_id)] = event
        self._latest_by_correlation.setdefault(str(event.correlation_id), {})["opportunity"] = event

    @handle(ResearchCompleted)
    async def on_research_completed(self, event: ResearchCompleted) -> None:
        """Cache research completed reports for debate-driven evaluation."""
        logger.info(
            "decision_coordinator_on_research_completed",
            symbol=getattr(event, "symbol", None),
            correlation_id=str(event.correlation_id),
        )
        symbol = getattr(event, "symbol", None) or "UNKNOWN"
        self._latest_research[symbol] = event
        bucket = self._latest_by_correlation.setdefault(str(event.correlation_id), {})
        bucket["research"] = event

        # Prefer repository payload when available
        if self._research_repository is not None:
            try:
                report = await self._research_repository.get(event.correlation_id)
                if report is not None:
                    bucket["research_report"] = (
                        report.model_dump() if hasattr(report, "model_dump") else dict(report)
                    )
            except Exception as exc:
                logger.debug("decision_research_repo_fetch_failed", error=str(exc))

    @handle(DebateCompleted)
    async def on_debate_completed(self, event: DebateCompleted) -> None:
        """Trigger evaluation when adversarial debate wraps up."""
        opp_raw = getattr(event, "opportunity_id", None) or str(event.correlation_id)
        try:
            opp_id = UUID(str(opp_raw))
        except Exception:
            opp_id = event.correlation_id

        logger.info(
            "decision_coordinator_on_debate_completed",
            opportunity_id=str(opp_id),
            outcome=getattr(event, "outcome", None),
        )

        bucket = self._latest_by_correlation.get(str(event.correlation_id), {})
        opp_event = bucket.get("opportunity") or self._latest_opportunities.get(str(opp_id))

        research_report = bucket.get("research_report") or {
            "overall_research_confidence": float(getattr(event, "research_confidence", 0.0) or 0.0),
            "supporting_evidence": [],
        }

        debate_report: Dict[str, Any] = {
            "consensus": {
                "debate_outcome": getattr(event, "outcome", "PASSED"),
                "debate_strength": float(getattr(event, "strength", 0.0) or 0.0),
                "contradictions": int(getattr(event, "contradictions", 0) or 0),
            }
        }
        if self._debate_repository is not None:
            try:
                deb = None
                if hasattr(self._debate_repository, "get_by_correlation_id"):
                    deb = await self._debate_repository.get_by_correlation_id(event.correlation_id)
                elif hasattr(self._debate_repository, "get"):
                    deb = await self._debate_repository.get(event.correlation_id)
                if deb is not None:
                    raw = deb.model_dump() if hasattr(deb, "model_dump") else dict(deb)
                    if "consensus" in raw:
                        debate_report = raw
                    else:
                        debate_report = {"consensus": raw}
            except Exception as exc:
                logger.debug("decision_debate_repo_fetch_failed", error=str(exc))

        market_snapshot: Dict[str, Any] = {
            "LTP": float(getattr(opp_event, "entry_price", 0.0) or 0.0) if opp_event else 0.0,
            "MarketQuality": 50.0,
            "LiquidityScore": 50.0,
            "Volatility": 50.0,
            "ATR": 5.0,
        }
        opportunity: Dict[str, Any] = {
            "side": "BUY",
            "score": 50.0,
            "option": "ATM CE",
            "expiry": "CURRENT_WEEK",
            "symbol": getattr(event, "symbol", None) or getattr(opp_event, "symbol", None) or "NIFTY",
        }
        if opp_event is not None:
            payload = getattr(opp_event, "payload", None) or {}
            if hasattr(opp_event, "model_dump"):
                try:
                    payload = {**opp_event.model_dump(), **(payload or {})}
                except Exception:
                    pass
            opportunity.update(
                {
                    "side": payload.get("side") or payload.get("direction") or opportunity["side"],
                    "score": float(payload.get("score") or payload.get("opportunity_score") or 50.0),
                    "option": payload.get("option") or payload.get("strike") or opportunity["option"],
                    "expiry": payload.get("expiry") or opportunity["expiry"],
                    "symbol": payload.get("symbol") or opportunity["symbol"],
                    "entry_price": payload.get("entry_price") or payload.get("premium"),
                    "quantity": payload.get("quantity"),
                }
            )
            for key in ("LTP", "ltp", "premium", "entry_price", "MarketQuality", "LiquidityScore", "Volatility", "ATR"):
                if key in payload and payload[key] is not None:
                    market_snapshot[key if key != "ltp" else "LTP"] = payload[key]
                    if key in {"premium", "entry_price"}:
                        market_snapshot["LTP"] = float(payload[key])

        market_regime = str(
            getattr(event, "market_regime", None)
            or (getattr(opp_event, "regime", None) if opp_event else None)
            or "UNKNOWN"
        )
        strategy = str(
            getattr(event, "strategy", None)
            or (getattr(opp_event, "strategy", None) if opp_event else None)
            or "DEFAULT"
        )

        await self.execute_evaluation(
            opportunity_id=opp_id,
            research_report=research_report,
            debate_report=debate_report,
            market_snapshot=market_snapshot,
            market_regime=market_regime,
            strategy=strategy,
            opportunity=opportunity,
        )


def event_outcome_default(debate_report: Dict[str, Any]) -> str:
    """Fallback debate outcome when consensus block is incomplete."""
    if not debate_report:
        return "PASSED"
    if "debate_outcome" in debate_report:
        return str(debate_report["debate_outcome"])
    return "PASSED"
