"""Strategy Engine unit and integration tests."""

from datetime import UTC, datetime
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

import pytest

from backend.app.core.state_machine.models import SystemState
from backend.app.modules.position.domain.entities import ActivePosition
from backend.app.modules.strategy_engine.domain.conditions import (
    CompositeCondition,
    IndicatorCondition,
    RegimeCondition,
)
from backend.app.modules.strategy_engine.domain.entities import Strategy
from backend.app.modules.strategy_engine.domain.enums import LogicOperator, Operator
from backend.app.modules.strategy_engine.services.condition_evaluator import ConditionEvaluator
from backend.app.modules.strategy_engine.services.engine import StrategyEngine
from backend.app.shared.events.indicator import IndicatorsCalculated


class TestConditionEvaluator:
    def setup_method(self) -> None:
        self.evaluator = ConditionEvaluator()

    def test_indicator_condition_gt(self) -> None:
        cond = IndicatorCondition(indicator="EMA_9", operator=Operator.GT, value=90.0)
        assert self.evaluator.evaluate(cond, {"EMA_9": 100.0}) is True

    def test_indicator_condition_lt_fail(self) -> None:
        cond = IndicatorCondition(indicator="RSI_14", operator=Operator.LT, value=50.0)
        assert self.evaluator.evaluate(cond, {"RSI_14": 60.0}) is False

    def test_crossover_condition_true(self) -> None:
        cond = IndicatorCondition(
            indicator="EMA_9", operator=Operator.CROSSES_ABOVE, value="EMA_20"
        )
        market_data = {
            "EMA_9": 101.0,
            "EMA_9_prev": 99.0,
            "EMA_20": 100.5,
            "EMA_20_prev": 100.0,
        }
        assert self.evaluator.evaluate(cond, market_data) is True

    def test_crossover_condition_false_no_cross(self) -> None:
        cond = IndicatorCondition(
            indicator="EMA_9", operator=Operator.CROSSES_ABOVE, value="EMA_20"
        )
        market_data = {
            "EMA_9": 102.0,
            "EMA_9_prev": 101.0,  # Already above
            "EMA_20": 100.5,
            "EMA_20_prev": 100.0,
        }
        assert self.evaluator.evaluate(cond, market_data) is False

    def test_composite_or_condition(self) -> None:
        cond_a = IndicatorCondition(indicator="EMA_9", operator=Operator.GT, value=100.0)  # False (99)
        cond_b = IndicatorCondition(indicator="RSI_14", operator=Operator.GT, value=50.0)  # True (55)
        composite = CompositeCondition(
            conditions=[cond_a, cond_b],
            logic=LogicOperator.OR,
        )

        market_data = {"EMA_9": 99.0, "RSI_14": 55.0}
        assert (
            self.evaluator.evaluate_group([composite], market_data, "TRENDING_UP")
            is True
        )


class TestStrategyEngine:
    def _make_engine(
        self,
        current_state: SystemState = SystemState.MARKET_ANALYSIS,
        has_active_position: bool = False,
    ):
        rabbitmq_manager = MagicMock()
        dead_letter_repo = MagicMock()
        settings = MagicMock()

        # Mock Repository
        repo = MagicMock()
        repo.list_all = AsyncMock(return_value=[])
        repo.save_signal = AsyncMock()

        # Mock StateMachine
        state_machine = MagicMock()
        state_machine.get_current_state = MagicMock(return_value=current_state)
        state_machine.is_state = MagicMock(return_value=(current_state == SystemState.MARKET_ANALYSIS))

        # Mock PositionManager
        position_manager = MagicMock()
        if has_active_position:
            pos = ActivePosition(
                correlation_id=uuid4(),
                symbol="NIFTY",
                option_type="CE",
                strike_price=24000.0,
                entry_price=100.0,
                current_price=100.0,
                quantity=50,
                initial_stop_loss=80.0,
                current_stop_loss=80.0,
                target_1=120.0,
            )
            position_manager.get_active_position = MagicMock(return_value=pos)
        else:
            position_manager.get_active_position = MagicMock(return_value=None)

        # Mock EventPublisher
        event_publisher = MagicMock()
        event_publisher.publish = AsyncMock()

        engine = StrategyEngine(
            rabbitmq_manager=rabbitmq_manager,
            dead_letter_repository=dead_letter_repo,
            settings=settings,
            strategy_repository=repo,
            state_machine=state_machine,
            position_manager=position_manager,
            event_publisher=event_publisher,
        )

        return engine, event_publisher

    @pytest.mark.asyncio
    async def test_signal_blocked_by_active_position(self) -> None:
        # State: MARKET_ANALYSIS, but active position exists
        engine, publisher = self._make_engine(
            current_state=SystemState.MARKET_ANALYSIS,
            has_active_position=True,
        )

        # Build active strategy cache
        strategy = Strategy(
            strategy_id=uuid4(),
            name="Test",
            description="Test strategy",
            entry_conditions=[
                IndicatorCondition(indicator="RSI_14", operator=Operator.GT, value=50.0)
            ],
        )
        engine.strategies = {strategy.strategy_id: strategy}

        event = IndicatorsCalculated(
            correlation_id=uuid4(),
            symbol="NIFTY",
            indicators=["RSI_14"],
            timestamp=datetime.now(UTC).isoformat(),
            indicator_set={"RSI_14": 60.0},
            regime="TRENDING_UP",
        )

        await engine.on_indicators_calculated(event)

        # Event publisher should not be called due to active position block
        publisher.publish.assert_not_called()

    @pytest.mark.asyncio
    async def test_signal_blocked_by_wrong_state(self) -> None:
        # State: USER_APPROVAL (not MARKET_ANALYSIS)
        engine, publisher = self._make_engine(
            current_state=SystemState.USER_APPROVAL,
            has_active_position=False,
        )

        # Build active strategy cache
        strategy = Strategy(
            strategy_id=uuid4(),
            name="Test",
            description="Test strategy",
            entry_conditions=[
                IndicatorCondition(indicator="RSI_14", operator=Operator.GT, value=50.0)
            ],
        )
        engine.strategies = {strategy.strategy_id: strategy}

        event = IndicatorsCalculated(
            correlation_id=uuid4(),
            symbol="NIFTY",
            indicators=["RSI_14"],
            timestamp=datetime.now(UTC).isoformat(),
            indicator_set={"RSI_14": 60.0},
            regime="TRENDING_UP",
        )

        await engine.on_indicators_calculated(event)

        # Event publisher should not be called due to wrong state block
        publisher.publish.assert_not_called()
