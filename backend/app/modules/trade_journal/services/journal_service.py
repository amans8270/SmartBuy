"""Journal service for managing trade diary entries."""

from datetime import UTC, datetime
from uuid import UUID, uuid4

import structlog

from backend.app.core.config.settings import Settings
from backend.app.core.events.publisher import EventPublisher
from backend.app.core.events.repositories import DeadLetterQueueRepository
from backend.app.core.events.subscriber import EventSubscriber, handle
from backend.app.core.rabbitmq.manager import RabbitMQManager
from backend.app.modules.position.repositories.position_repository import PositionRepository
from backend.app.modules.decision.repositories.recommendation_repository import (
    RecommendationRepository,
)
from backend.app.modules.learning.repositories.learning_repository import LearningRepository
from backend.app.modules.trade_journal.domain.entities import JournalEntry
from backend.app.modules.trade_journal.repositories.journal_repository import JournalRepository
from backend.app.shared.events.learning import PostTradeAnalysisCompleted

logger = structlog.get_logger(__name__)


class JournalService(EventSubscriber):
    """Subscribes to trade analysis completion to auto-populate journal entries."""

    def __init__(
        self,
        rabbitmq_manager: RabbitMQManager,
        dead_letter_repository: DeadLetterQueueRepository,
        settings: Settings,
        position_repository: PositionRepository,
        recommendation_repository: RecommendationRepository,
        learning_repository: LearningRepository,
        journal_repository: JournalRepository,
        event_publisher: EventPublisher,
    ) -> None:
        super().__init__(
            rabbitmq_manager=rabbitmq_manager,
            dead_letter_repository=dead_letter_repository,
            settings=settings,
            module="trade_journal",
        )
        self._position_repository = position_repository
        self._recommendation_repository = recommendation_repository
        self._learning_repository = learning_repository
        self._journal_repository = journal_repository
        self._event_publisher = event_publisher

    @handle(PostTradeAnalysisCompleted)
    async def on_post_trade_analysis_completed(
        self, event: PostTradeAnalysisCompleted
    ) -> None:
        """Auto-populate journal entry when post-trade analysis completes."""
        position_id = event.trade_id
        correlation_id = event.correlation_id

        logger.info(
            "post_trade_analysis_received_by_journal",
            position_id=str(position_id),
            correlation_id=str(correlation_id),
        )

        try:
            await self.auto_generate_entry(position_id, correlation_id)
        except Exception as exc:
            logger.error(
                "journal_auto_generation_failed",
                position_id=str(position_id),
                error=str(exc),
            )
            raise

    async def auto_generate_entry(
        self, position_id: UUID, correlation_id: UUID
    ) -> JournalEntry:
        """Compile and save a new system-generated journal entry."""
        # 1. Fetch Position
        position = await self._position_repository.get(position_id)
        if not position:
            raise ValueError(f"Position not found: {position_id}")

        # Check if already exists
        existing = await self._journal_repository.get_by_position_id(position_id)
        if existing:
            logger.info("journal_entry_already_exists", position_id=str(position_id))
            return existing

        # 2. Fetch Recommendation
        rec = await self._recommendation_repository.get(correlation_id)

        # 3. Fetch Learning Analysis
        analysis = await self._learning_repository.get(correlation_id)

        # Construct textual fields
        opt_type = position.option_type
        setup = f"{position.symbol} {opt_type} trade"
        if rec and rec.key_factors:
            setup += f" using strategy factors: {', '.join(rec.key_factors)}"

        entry_reason = rec.reasoning if rec else "No entry reasoning available."
        exit_reason = (
            f"Exit triggered via {position.exit_reason or 'UNKNOWN'} "
            f"at exit price {position.exit_price or 0.0}."
        )

        lessons = (
            "; ".join(analysis.lessons_learned)
            if (analysis and analysis.lessons_learned)
            else "No lessons compiled."
        )

        entry = JournalEntry(
            position_id=position_id,
            trade_date=position.entry_time.date() if position.entry_time else datetime.now(UTC).date(),
            symbol=position.symbol,
            option_type=opt_type,
            strike=position.strike_price,
            entry_price=position.entry_price,
            exit_price=position.exit_price or 0.0,
            quantity=position.quantity,
            pnl=position.pnl,
            setup_description=setup,
            entry_reasoning=entry_reason,
            exit_reasoning=exit_reason,
            lessons_learned=lessons,
            emotional_state=None,
            tags=[],
            user_notes=None,
        )

        await self._journal_repository.save(entry)
        logger.info("journal_entry_created", entry_id=str(entry.entry_id))
        return entry

    async def update_entry(self, entry_id: UUID, updates: dict) -> JournalEntry:
        """Update user-modifiable fields of a journal entry."""
        entry = await self._journal_repository.get(entry_id)
        if not entry:
            raise ValueError(f"Journal entry not found: {entry_id}")

        # Enforce Immutable Constraints: Allow only specific keys
        allowed_updates = {"emotional_state", "tags", "user_notes"}
        for k in updates:
            if k not in allowed_updates:
                raise ValueError(
                    f"Cannot modify immutable field '{k}'. Only user_notes, emotional_state, and tags are editable."
                )

        # Apply updates
        if "emotional_state" in updates:
            entry.emotional_state = updates["emotional_state"]
        if "tags" in updates:
            entry.tags = updates["tags"]
        if "user_notes" in updates:
            entry.user_notes = updates["user_notes"]

        entry.updated_at = datetime.now(UTC)
        await self._journal_repository.update(entry)
        return entry
