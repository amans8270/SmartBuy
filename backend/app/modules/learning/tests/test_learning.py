"""Learning department unit tests."""

import pytest
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

from backend.app.modules.position.domain.entities import ActivePosition
from backend.app.modules.position.domain.enums import PositionStatus
from backend.app.modules.decision.domain.entities import TradeRecommendation
from backend.app.modules.learning.domain.entities import TradeAnalysis, AgentScore
from backend.app.modules.learning.services.agent_evaluator import AgentEvaluator


class TestAgentEvaluator:
    def setup_method(self) -> None:
        self.evaluator = AgentEvaluator()

    def test_learning_scores_research_accuracy(self) -> None:
        pos = ActivePosition(
            correlation_id=uuid4(),
            symbol="NIFTY",
            option_type="CE",
            strike_price=24500.0,
            entry_price=150.0,
            current_price=160.0,
            quantity=100,
            initial_stop_loss=130.0,
            current_stop_loss=130.0,
            target_1=180.0,
            pnl=1000.0,  # positive PNL = WIN
            status=PositionStatus.CLOSED,
            highest_price_since_entry=160.0,
        )

        rec = TradeRecommendation(
            correlation_id=pos.correlation_id,
            action="BUY",
            symbol="NIFTY",
            option_type="CE",
            strike_price=24500.0,
            entry_price=150.0,
            stop_loss=130.0,
            target_1=180.0,
            quantity=100,
            probability_score=0.8,
            confidence_score=0.8,
            risk_reward_ratio=1.5,
            reasoning="Test",
            key_factors=[],
        )

        report = MagicMock()
        report.overall_bias = "BULLISH"

        outcome, research_score, decision_score, execution_score, agent_scores = (
            self.evaluator.evaluate(pos, rec, report)
        )

        assert outcome == "WIN"
        assert research_score == 70.0
        assert research_score > 50.0
        assert decision_score == 50.0  # target_1 not hit, exit not stop loss
        assert execution_score == 100.0  # no slippage

    def test_decision_score_target_hit(self) -> None:
        pos = ActivePosition(
            correlation_id=uuid4(),
            symbol="NIFTY",
            option_type="CE",
            strike_price=24500.0,
            entry_price=150.0,
            current_price=180.0,
            quantity=100,
            initial_stop_loss=130.0,
            current_stop_loss=130.0,
            target_1=180.0,
            pnl=3000.0,
            status=PositionStatus.CLOSED,
            highest_price_since_entry=185.0,  # target_1 was 180, so hit!
        )

        outcome, research_score, decision_score, execution_score, agent_scores = (
            self.evaluator.evaluate(pos, None, None)
        )
        assert decision_score == 100.0

    def test_decision_score_stop_loss_hit(self) -> None:
        pos = ActivePosition(
            correlation_id=uuid4(),
            symbol="NIFTY",
            option_type="CE",
            strike_price=24500.0,
            entry_price=150.0,
            current_price=130.0,
            quantity=100,
            initial_stop_loss=130.0,
            current_stop_loss=130.0,
            target_1=180.0,
            pnl=-2000.0,
            status=PositionStatus.CLOSED,
            highest_price_since_entry=150.0,
            exit_reason="STOP_LOSS",
        )

        outcome, research_score, decision_score, execution_score, agent_scores = (
            self.evaluator.evaluate(pos, None, None)
        )
        assert decision_score == 0.0


class TestLearningDepartment:
    def _make_department(self):
        from backend.app.modules.learning.services.department import LearningDepartment
        settings = MagicMock()
        settings.event_max_retries = 3
        settings.event_retry_base_delay_seconds = 1.0
        settings.event_retry_max_delay_seconds = 60.0

        dept = LearningDepartment(
            rabbitmq_manager=MagicMock(),
            dead_letter_repository=MagicMock(),
            settings=settings,
            research_repository=MagicMock(),
            recommendation_repository=MagicMock(),
            position_repository=MagicMock(),
            learning_repository=MagicMock(),
            event_publisher=MagicMock(),
        )
        dept._research_repository.get = AsyncMock()
        dept._recommendation_repository.get = AsyncMock()
        dept._position_repository.get = AsyncMock()
        dept._learning_repository.save = AsyncMock()
        dept._event_publisher.publish = AsyncMock()
        return dept

    @pytest.mark.asyncio
    async def test_learning_department_on_position_closed(self) -> None:
        dept = self._make_department()
        cid = uuid4()
        pid = uuid4()

        pos = ActivePosition(
            position_id=pid,
            correlation_id=cid,
            symbol="NIFTY",
            option_type="CE",
            strike_price=24500.0,
            entry_price=150.0,
            current_price=160.0,
            quantity=100,
            initial_stop_loss=130.0,
            current_stop_loss=130.0,
            target_1=180.0,
            pnl=1000.0,
            status=PositionStatus.CLOSED,
            highest_price_since_entry=160.0,
        )
        dept._position_repository.get.return_value = pos

        event = MagicMock()
        event.correlation_id = cid
        event.position_id = pid

        await dept.on_position_closed(event)

        dept._learning_repository.save.assert_called_once()
        dept._event_publisher.publish.assert_called_once()
        published = dept._event_publisher.publish.call_args[0][0]
        assert published.event_name == "PostTradeAnalysisCompleted"
