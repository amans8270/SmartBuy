"""Decision Coordinator orchestrating engines and drafting DecisionReport."""

from datetime import UTC, datetime
from pydantic import BaseModel, Field
import structlog

from backend.app.modules.ai.decision.engines.probability_engine import ProbabilityEngine
from backend.app.modules.ai.decision.engines.conflict_engine import ConflictEngine
from backend.app.modules.ai.decision.engines.recommendation_engine import RecommendationEngine
from backend.app.modules.ai.decision.engines.explanation_engine import ExplanationEngine
from backend.app.modules.ai.decision.validators.decision_validator import LLMPrediction
from backend.app.shared.interfaces.llm_client import LLMClient

logger = structlog.get_logger(__name__)


class DecisionReport(BaseModel):
    """Aggregated final decision output from all decision engines."""

    probability_score: int
    conflicts: list[str]
    prediction: LLMPrediction
    explanation: str
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


class DecisionCoordinator:
    """Orchestrates all decision-making engines to construct a final DecisionReport."""

    def __init__(self, llm_client: LLMClient) -> None:
        self._llm_client = llm_client
        self._probability_engine = ProbabilityEngine(llm_client)
        self._conflict_engine = ConflictEngine(llm_client)
        self._recommendation_engine = RecommendationEngine(llm_client)
        self._explanation_engine = ExplanationEngine(llm_client)

    async def decide(self, research_context: dict, mentor_context: dict = None) -> DecisionReport:
        """Run the full decision-making pipeline."""
        logger.info("decision_coordinator_started", symbol=research_context.get("symbol"))

        # 1. Get Probability
        probability = await self._probability_engine.calculate(research_context)

        # 2. Get Conflicts
        conflicts = await self._conflict_engine.scan_conflicts(research_context)

        # 3. Get Recommendation
        decision_context = {
            "research": research_context,
            "mentor": mentor_context or {},
        }
        prediction = await self._recommendation_engine.recommend(decision_context)

        # 4. Get Explanation
        explanation = await self._explanation_engine.explain(prediction, research_context)

        report = DecisionReport(
            probability_score=probability,
            conflicts=conflicts,
            prediction=prediction,
            explanation=explanation,
        )

        logger.info(
            "decision_coordinator_completed",
            action=prediction.action,
            probability=probability,
            conflicts_count=len(conflicts),
        )
        return report
