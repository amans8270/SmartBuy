"""Trade journal unit tests."""

import pytest
from datetime import UTC, datetime
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

from backend.app.modules.position.domain.entities import ActivePosition
from backend.app.modules.position.domain.enums import PositionStatus
from backend.app.modules.decision.domain.entities import TradeRecommendation
from backend.app.modules.learning.domain.entities import TradeAnalysis
from backend.app.modules.trade_journal.services.journal_service import JournalService
from backend.app.modules.trade_journal.domain.entities import JournalEntry


class TestJournalService:
    def _make_service(self):
        settings = MagicMock()
        settings.event_max_retries = 3
        settings.event_retry_base_delay_seconds = 1.0
        settings.event_retry_max_delay_seconds = 60.0

        service = JournalService(
            rabbitmq_manager=MagicMock(),
            dead_letter_repository=MagicMock(),
            settings=settings,
            position_repository=MagicMock(),
            recommendation_repository=MagicMock(),
            learning_repository=MagicMock(),
            journal_repository=MagicMock(),
            event_publisher=MagicMock(),
        )
        service._position_repository.get = AsyncMock()
        service._recommendation_repository.get = AsyncMock()
        service._learning_repository.get = AsyncMock()
        service._journal_repository.save = AsyncMock()
        service._journal_repository.get_by_position_id = AsyncMock(return_value=None)
        service._journal_repository.get = AsyncMock()
        service._journal_repository.update = AsyncMock()
        return service

    @pytest.mark.asyncio
    async def test_journal_auto_generation(self) -> None:
        service = self._make_service()
        pid = uuid4()
        cid = uuid4()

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
            exit_reason="STOP_LOSS",
            exit_price=130.0,
            entry_time=datetime(2026, 7, 10, 10, 0, tzinfo=UTC),
        )

        rec = TradeRecommendation(
            correlation_id=cid,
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
            reasoning="Expected bounce from major EMA support.",
            key_factors=["EMA_Bounce", "PCR_High"],
        )

        analysis = TradeAnalysis(
            position_id=pid,
            correlation_id=cid,
            outcome="WIN",
            research_quality_score=70.0,
            decision_quality_score=50.0,
            execution_quality_score=100.0,
            agent_scores=[],
            lessons_learned=["Test lesson"],
        )

        service._position_repository.get.return_value = pos
        service._recommendation_repository.get.return_value = rec
        service._learning_repository.get.return_value = analysis

        entry = await service.auto_generate_entry(pid, cid)

        assert entry.position_id == pid
        assert "EMA_Bounce" in entry.setup_description
        assert "PCR_High" in entry.setup_description
        assert entry.entry_reasoning == "Expected bounce from major EMA support."
        assert entry.pnl == 1000.0
        service._journal_repository.save.assert_called_once()

    @pytest.mark.asyncio
    async def test_update_allowed_fields(self) -> None:
        service = self._make_service()
        entry_id = uuid4()
        entry = JournalEntry(
            entry_id=entry_id,
            position_id=uuid4(),
            trade_date=datetime.now(UTC).date(),
            symbol="NIFTY",
            option_type="CE",
            strike=24500.0,
            entry_price=150.0,
            exit_price=160.0,
            quantity=100,
            pnl=1000.0,
            setup_description="Test setup",
            entry_reasoning="Test entry reasoning",
            exit_reasoning="Test exit reasoning",
            lessons_learned="Test lessons learned",
        )
        service._journal_repository.get.return_value = entry

        # Valid updates
        updated = await service.update_entry(entry_id, {"emotional_state": "Calm", "user_notes": "Great trade"})
        assert updated.emotional_state == "Calm"
        assert updated.user_notes == "Great trade"
        service._journal_repository.update.assert_called_once()

    @pytest.mark.asyncio
    async def test_update_rejects_immutable_fields(self) -> None:
        service = self._make_service()
        entry_id = uuid4()
        entry = JournalEntry(
            entry_id=entry_id,
            position_id=uuid4(),
            trade_date=datetime.now(UTC).date(),
            symbol="NIFTY",
            option_type="CE",
            strike=24500.0,
            entry_price=150.0,
            exit_price=160.0,
            quantity=100,
            pnl=1000.0,
            setup_description="Test setup",
            entry_reasoning="Test entry reasoning",
            exit_reasoning="Test exit reasoning",
            lessons_learned="Test lessons learned",
        )
        service._journal_repository.get.return_value = entry

        with pytest.raises(ValueError, match="Cannot modify immutable field"):
            await service.update_entry(entry_id, {"setup_description": "New setup"})
