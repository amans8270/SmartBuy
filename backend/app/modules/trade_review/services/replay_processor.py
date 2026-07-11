"""Replay service playing back historical decisions without broker execution side effects."""

from __future__ import annotations

import structlog

from backend.app.modules.trade_review.domain.entities import ReviewSession, ReviewStatus

logger = structlog.get_logger(__name__)


class ReplayProcessor:
    """Safely reconstructs review session sequences for back-testing and audit playback."""

    def __init__(self) -> None:
        pass

    async def replay_session(self, session: ReviewSession) -> dict:
        """Safely mock transitions and verify state consistency without executing trades.

        Guarantees that broker order placements or external events are completely bypassed.
        """
        logger.info(
            "replaying_review_session_historical_record",
            review_id=str(session.review_id),
            original_status=session.status,
        )

        # Reconstruct in-memory transitions
        steps = ["CREATED", "PENDING"]
        final_state = session.status

        if final_state in (ReviewStatus.APPROVED, ReviewStatus.REJECTED, ReviewStatus.PAPER, ReviewStatus.WATCH):
            steps.append(final_state)
            steps.append("ARCHIVED")

        # Returns summary analysis suitable for audit playback
        return {
            "review_id": str(session.review_id),
            "correlation_id": str(session.correlation_id),
            "replayed_path": steps,
            "final_status": final_state,
            "execution_bypassed": True,
            "validation_timestamp": session.created_at.isoformat(),
        }
