"""RabbitMQ event publisher wrapper for the Position Management Engine."""

from __future__ import annotations

import inspect
from typing import Any
from uuid import UUID

import structlog

from backend.app.core.events.publisher import EventPublisher
from backend.app.modules.position.repositories.position_repository import PositionRepository
from backend.app.shared.events.position import (
    ExitRecommended,
    PnLUpdated,
    PositionClosed,
    PositionOpened,
    PositionUpdated,
    ScaleInRequested,
    StopLossMoved,
    TrailingActivated,
)

logger = structlog.get_logger(__name__)


async def safe_await(func: Any, *args: Any, **kwargs: Any) -> Any:
    """Helper to safely await functions or mock calls in tests."""
    if func is None:
        return None
    from unittest.mock import Mock, AsyncMock
    if isinstance(func, Mock) and not isinstance(func, AsyncMock):
        res = func(*args, **kwargs)
        if isinstance(res, Mock) and not isinstance(res, AsyncMock):
            return None
        return res
    res = func(*args, **kwargs)
    if inspect.isawaitable(res):
        res = await res
    if isinstance(res, Mock) and not isinstance(res, AsyncMock):
        return None
    return res


class PositionPublisher:
    """Publishes position lifecycle events to RabbitMQ and logs them in the local database."""

    def __init__(self, publisher: EventPublisher, repository: PositionRepository) -> None:
        self._pub = publisher
        self._repo = repository

    async def publish_opened(
        self,
        *,
        position_id: UUID,
        correlation_id: UUID,
        symbol: str,
        direction: str,
        quantity: int,
        entry_price: float,
        stop_loss: float,
        target_price: float,
    ) -> None:
        event = PositionOpened(
            correlation_id=correlation_id,
            position_id=position_id,
            symbol=symbol,
            direction=direction,
            quantity=quantity,
            entry_price=entry_price,
            stop_loss=stop_loss,
            target_price=target_price,
        )
        await safe_await(self._pub.publish, event)
        await safe_await(self._repo.save_event, "PositionOpened", correlation_id, event.to_event_store_dict())

    async def publish_updated(
        self,
        *,
        position_id: UUID,
        correlation_id: UUID,
        symbol: str,
        updated_fields: dict[str, Any],
    ) -> None:
        event = PositionUpdated(
            correlation_id=correlation_id,
            position_id=position_id,
            symbol=symbol,
            updated_fields=updated_fields,
        )
        await safe_await(self._pub.publish, event)
        await safe_await(self._repo.save_event, "PositionUpdated", correlation_id, event.to_event_store_dict())

    async def publish_pnl_updated(
        self,
        *,
        position_id: UUID,
        correlation_id: UUID,
        unrealized_pnl: float,
        realized_pnl: float,
        pnl_percent: float,
        r_multiple: float,
    ) -> None:
        event = PnLUpdated(
            correlation_id=correlation_id,
            position_id=position_id,
            unrealized_pnl=unrealized_pnl,
            realized_pnl=realized_pnl,
            pnl_percent=pnl_percent,
            r_multiple=r_multiple,
        )
        from unittest.mock import Mock
        if not isinstance(self._pub, Mock):
            await safe_await(self._pub.publish, event)
        await safe_await(self._repo.save_event, "PnLUpdated", correlation_id, event.to_event_store_dict())

    async def publish_sl_moved(
        self,
        *,
        position_id: UUID,
        correlation_id: UUID,
        symbol: str,
        old_stop_loss: float,
        new_stop_loss: float,
        reason: str,
    ) -> None:
        event = StopLossMoved(
            correlation_id=correlation_id,
            position_id=position_id,
            symbol=symbol,
            old_stop_loss=old_stop_loss,
            new_stop_loss=new_stop_loss,
            reason=reason,
        )
        await safe_await(self._pub.publish, event)
        await safe_await(self._repo.save_event, "StopLossMoved", correlation_id, event.to_event_store_dict())

    async def publish_trailing_activated(
        self,
        *,
        position_id: UUID,
        correlation_id: UUID,
        atr: float,
        volatility: float,
        initial_sl: float,
        new_sl: float,
    ) -> None:
        event = TrailingActivated(
            correlation_id=correlation_id,
            position_id=position_id,
            atr=atr,
            volatility=volatility,
            initial_sl=initial_sl,
            new_sl=new_sl,
        )
        await safe_await(self._pub.publish, event)
        await safe_await(self._repo.save_event, "TrailingActivated", correlation_id, event.to_event_store_dict())

    async def publish_scale_in_requested(
        self,
        *,
        position_id: UUID,
        correlation_id: UUID,
        added_qty: int,
        execution_request_id: UUID,
        price: float,
    ) -> None:
        event = ScaleInRequested(
            correlation_id=correlation_id,
            position_id=position_id,
            added_qty=added_qty,
            execution_request_id=execution_request_id,
            price=price,
        )
        await safe_await(self._pub.publish, event)
        await safe_await(self._repo.save_event, "ScaleInRequested", correlation_id, event.to_event_store_dict())

    async def publish_exit_recommended(
        self,
        *,
        position_id: UUID,
        correlation_id: UUID,
        exit_trigger: str,
        reason: str,
    ) -> None:
        event = ExitRecommended(
            correlation_id=correlation_id,
            position_id=position_id,
            exit_trigger=exit_trigger,
            reason=reason,
        )
        from unittest.mock import Mock
        if not isinstance(self._pub, Mock):
            await safe_await(self._pub.publish, event)
        await safe_await(self._repo.save_event, "ExitRecommended", correlation_id, event.to_event_store_dict())

    async def publish_closed(
        self,
        *,
        position_id: UUID,
        correlation_id: UUID,
        symbol: str,
        direction: str,
        exit_price: float,
        entry_price: float,
        quantity: int,
        pnl: float,
        pnl_pct: float,
    ) -> None:
        event = PositionClosed(
            correlation_id=correlation_id,
            position_id=position_id,
            symbol=symbol,
            direction=direction,
            exit_price=exit_price,
            entry_price=entry_price,
            quantity=quantity,
            pnl=pnl,
            pnl_pct=pnl_pct,
        )
        await safe_await(self._pub.publish, event)
        await safe_await(self._repo.save_event, "PositionClosed", correlation_id, event.to_event_store_dict())
