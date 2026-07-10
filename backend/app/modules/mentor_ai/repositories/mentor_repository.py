"""Mentor AI database repository."""

from datetime import date
from uuid import UUID, uuid4

from sqlalchemy import select, update

from backend.app.core.database.manager import DatabaseManager
from backend.app.core.database.models import (
    MentorContextRecord,
    ChatSessionRecord,
    ChatMessageRecord,
)
from backend.app.modules.mentor_ai.domain.entities import MentorContext, ChatSession, ChatMessage


def _context_from_record(rec: MentorContextRecord) -> MentorContext:
    return MentorContext(
        context_id=rec.context_id,
        date=rec.date,
        bias=rec.bias,  # type: ignore[arg-type]
        focus=rec.focus,
        avoid=rec.avoid,
        watch_levels=rec.watch_levels,
        context_confidence=rec.context_confidence,
        raw_notes=rec.raw_notes,
        created_at=rec.created_at,
    )


class MentorRepository:
    """Persistence boundary for daily mentor contexts and chat sessions."""

    def __init__(self, database_manager: DatabaseManager) -> None:
        self._database_manager = database_manager

    async def get_context_for_date(self, d: date) -> MentorContext | None:
        """Retrieve daily context for a specific date, if one exists."""
        async with self._database_manager.session() as session:
            result = await session.execute(
                select(MentorContextRecord)
                .where(MentorContextRecord.date == d)
                .limit(1)
            )
            record = result.scalar_one_or_none()
            return _context_from_record(record) if record else None

    async def save_context(self, context: MentorContext) -> None:
        """Save or update today's daily context."""
        async with self._database_manager.session() as session:
            # Check for existing record for today's date
            result = await session.execute(
                select(MentorContextRecord)
                .where(MentorContextRecord.date == context.date)
                .limit(1)
            )
            record = result.scalar_one_or_none()

            if record:
                # Update existing context
                await session.execute(
                    update(MentorContextRecord)
                    .where(MentorContextRecord.context_id == record.context_id)
                    .values(
                        bias=context.bias,
                        focus=context.focus,
                        avoid=context.avoid,
                        watch_levels=context.watch_levels,
                        context_confidence=context.context_confidence,
                        raw_notes=context.raw_notes,
                    )
                )
            else:
                # Insert new context
                record = MentorContextRecord(
                    context_id=context.context_id,
                    date=context.date,
                    bias=context.bias,
                    focus=context.focus,
                    avoid=context.avoid,
                    watch_levels=context.watch_levels,
                    context_confidence=context.context_confidence,
                    raw_notes=context.raw_notes,
                )
                session.add(record)
            
            await session.commit()

    async def create_chat_session(self) -> ChatSession:
        """Initialize a new chat session."""
        async with self._database_manager.session() as session:
            record = ChatSessionRecord(session_id=uuid4())
            session.add(record)
            await session.commit()
            return ChatSession(session_id=record.session_id, created_at=record.created_at)

    async def save_message(self, msg: ChatMessage) -> None:
        """Persist a chat message."""
        async with self._database_manager.session() as session:
            record = ChatMessageRecord(
                message_id=msg.message_id,
                session_id=msg.session_id,
                role=msg.role,
                content=msg.content,
                timestamp=msg.timestamp,
            )
            session.add(record)
            await session.commit()

    async def get_messages_for_session(self, session_id: UUID) -> list[ChatMessage]:
        """Fetch message history for a chat session."""
        async with self._database_manager.session() as session:
            result = await session.execute(
                select(ChatMessageRecord)
                .where(ChatMessageRecord.session_id == session_id)
                .order_by(ChatMessageRecord.timestamp.asc())
            )
            records = result.scalars().all()
            return [
                ChatMessage(
                    message_id=r.message_id,
                    session_id=r.session_id,
                    role=r.role,  # type: ignore[arg-type]
                    content=r.content,
                    timestamp=r.timestamp,
                )
                for r in records
            ]
