"""Position persistence repository supporting timeline, metrics, and sizing additions history."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from typing import Optional
from uuid import UUID

import structlog
from sqlalchemy import text

from backend.app.core.database.manager import DatabaseManager
from backend.app.modules.position.domain.entities import (
    ActivePosition,
    ExitHistoryItem,
    PnLMetrics,
    PositionMetrics,
    PositionTimelineItem,
    ScaleInHistoryItem,
    StopLossHistoryItem,
    TrailingHistoryItem,
)
from backend.app.modules.position.domain.enums import PositionStatus

logger = structlog.get_logger(__name__)


class PositionRepository:
    """Manages database persistence of ActivePositions, history, metrics, and timelines."""

    def __init__(self, database_manager: DatabaseManager) -> None:
        self._db = database_manager

    # ------------------------------------------------------------------
    # Position persistence
    # ------------------------------------------------------------------

    async def save(self, position: ActivePosition) -> None:
        """Create a new position record."""
        async with self._db.session() as db:
            await db.execute(
                text(
                    "INSERT INTO positions ("
                    "   position_id, correlation_id, symbol, option_type, strike_price, "
                    "   entry_price, current_price, quantity, initial_stop_loss, current_stop_loss, "
                    "   target_1, target_2, pnl, pnl_percent, status, highest_price_since_entry, "
                    "   lowest_price_since_entry, entry_time, created_at, updated_at"
                    ") VALUES ("
                    "   :pid, :cid, :symbol, :option_type, :strike_price, "
                    "   :entry_price, :current_price, :quantity, :initial_stop_loss, :current_stop_loss, "
                    "   :target_1, :target_2, :pnl, :pnl_percent, :status, :highest_price, "
                    "   :lowest_price, :entry_time, :created_at, :updated_at"
                    ")"
                ),
                {
                    "pid": str(position.position_id),
                    "cid": str(position.correlation_id),
                    "symbol": position.symbol,
                    "option_type": position.option_type,
                    "strike_price": position.strike_price,
                    "entry_price": position.entry_price,
                    "current_price": position.current_price,
                    "quantity": position.quantity,
                    "initial_stop_loss": position.initial_stop_loss,
                    "current_stop_loss": position.current_stop_loss,
                    "target_1": position.target_1,
                    "target_2": position.target_2,
                    "pnl": position.pnl,
                    "pnl_percent": position.pnl_percent,
                    "status": position.status.value,
                    "highest_price": position.highest_price_since_entry,
                    "lowest_price": position.lowest_price_since_entry,
                    "entry_time": position.entry_time,
                    "created_at": datetime.now(UTC),
                    "updated_at": datetime.now(UTC),
                },
            )
            await db.commit()

    async def update(self, position: ActivePosition) -> None:
        """Update an existing position record."""
        async with self._db.session() as db:
            await db.execute(
                text(
                    "UPDATE positions SET "
                    "   current_price = :current_price, "
                    "   current_stop_loss = :current_stop_loss, "
                    "   pnl = :pnl, "
                    "   pnl_percent = :pnl_percent, "
                    "   status = :status, "
                    "   highest_price_since_entry = :highest_price, "
                    "   lowest_price_since_entry = :lowest_price, "
                    "   exit_price = :exit_price, "
                    "   exit_time = :exit_time, "
                    "   exit_reason = :exit_reason, "
                    "   updated_at = :updated_at "
                    "WHERE position_id = :pid"
                ),
                {
                    "current_price": position.current_price,
                    "current_stop_loss": position.current_stop_loss,
                    "pnl": position.pnl,
                    "pnl_percent": position.pnl_percent,
                    "status": position.status.value,
                    "highest_price": position.highest_price_since_entry,
                    "lowest_price": position.lowest_price_since_entry,
                    "exit_price": position.exit_price,
                    "exit_time": position.exit_time,
                    "exit_reason": position.exit_reason,
                    "updated_at": datetime.now(UTC),
                    "pid": str(position.position_id),
                },
            )
            await db.commit()

    async def get(self, position_id: UUID) -> Optional[ActivePosition]:
        """Fetch position by ID."""
        async with self._db.session() as db:
            result = await db.execute(
                text("SELECT * FROM positions WHERE position_id = :pid"),
                {"pid": str(position_id)},
            )
            row = result.mappings().fetchone()
            if not row:
                return None
            return _row_to_position(row)

    async def get_active_position(self) -> Optional[ActivePosition]:
        """Fetch the current active position if it exists."""
        async with self._db.session() as db:
            result = await db.execute(
                text(
                    "SELECT * FROM positions "
                    "WHERE status NOT IN ('CLOSED', 'ARCHIVED', 'FAILED') "
                    "ORDER BY created_at DESC LIMIT 1"
                )
            )
            row = result.mappings().fetchone()
            if not row:
                return None
            return _row_to_position(row)

    async def get_closed_positions(self, limit: int = 50, offset: int = 0) -> list[ActivePosition]:
        """Fetch historical closed positions."""
        async with self._db.session() as db:
            result = await db.execute(
                text(
                    "SELECT * FROM positions WHERE status IN ('CLOSED', 'ARCHIVED', 'FAILED') "
                    "ORDER BY created_at DESC LIMIT :limit OFFSET :offset"
                ),
                {"limit": limit, "offset": offset},
            )
            rows = result.mappings().fetchall()
            return [_row_to_position(row) for row in rows]

    # ------------------------------------------------------------------
    # Timeline persistence
    # ------------------------------------------------------------------

    async def save_timeline_item(self, item: PositionTimelineItem) -> None:
        """Persist a timeline event."""
        async with self._db.session() as db:
            await db.execute(
                text(
                    "INSERT INTO position_timeline ("
                    "   timeline_id, position_id, correlation_id, event_type, message, timestamp"
                    ") VALUES ("
                    "   :tid, :pid, :cid, :etype, :msg, :timestamp"
                    ")"
                ),
                {
                    "tid": str(item.timeline_id),
                    "pid": str(item.position_id),
                    "cid": str(item.correlation_id),
                    "etype": item.event_type,
                    "msg": item.message,
                    "timestamp": item.timestamp,
                },
            )
            await db.commit()

    async def get_timeline(self, position_id: UUID) -> list[PositionTimelineItem]:
        """Fetch timeline logs for position."""
        async with self._db.session() as db:
            result = await db.execute(
                text("SELECT * FROM position_timeline WHERE position_id = :pid ORDER BY timestamp ASC"),
                {"pid": str(position_id)},
            )
            rows = result.mappings().fetchall()
            return [
                PositionTimelineItem(
                    timeline_id=UUID(row["timeline_id"]) if isinstance(row["timeline_id"], str) else row["timeline_id"],
                    position_id=UUID(row["position_id"]) if isinstance(row["position_id"], str) else row["position_id"],
                    correlation_id=UUID(row["correlation_id"]) if isinstance(row["correlation_id"], str) else row["correlation_id"],
                    event_type=row["event_type"],
                    message=row["message"],
                    timestamp=row["timestamp"],
                )
                for row in rows
            ]

    # ------------------------------------------------------------------
    # Metrics, P&L, SL, and Trailing History
    # ------------------------------------------------------------------

    async def save_metrics(self, metrics: PositionMetrics) -> None:
        """Persist a Greeks/spread metrics snapshot."""
        async with self._db.session() as db:
            await db.execute(
                text(
                    "INSERT INTO position_metrics ("
                    "   metrics_id, position_id, ltp, bid, ask, spread, delta, gamma, theta, vega, iv, timestamp"
                    ") VALUES ("
                    "   :mid, :pid, :ltp, :bid, :ask, :spread, :delta, :gamma, :theta, :vega, :iv, :timestamp"
                    ")"
                ),
                {
                    "mid": str(metrics.metrics_id),
                    "pid": str(metrics.position_id),
                    "ltp": metrics.ltp,
                    "bid": metrics.bid,
                    "ask": metrics.ask,
                    "spread": metrics.spread,
                    "delta": metrics.delta,
                    "gamma": metrics.gamma,
                    "theta": metrics.theta,
                    "vega": metrics.vega,
                    "iv": metrics.iv,
                    "timestamp": metrics.timestamp,
                },
            )
            await db.commit()

    async def get_latest_metrics(self, position_id: UUID) -> Optional[PositionMetrics]:
        """Fetch the most recent metrics snapshot for a position."""
        async with self._db.session() as db:
            result = await db.execute(
                text("SELECT * FROM position_metrics WHERE position_id = :pid ORDER BY timestamp DESC LIMIT 1"),
                {"pid": str(position_id)},
            )
            row = result.mappings().fetchone()
            if not row:
                return None
            return PositionMetrics(
                metrics_id=UUID(row["metrics_id"]) if isinstance(row["metrics_id"], str) else row["metrics_id"],
                position_id=UUID(row["position_id"]) if isinstance(row["position_id"], str) else row["position_id"],
                ltp=row["ltp"],
                bid=row["bid"],
                ask=row["ask"],
                spread=row["spread"],
                delta=row["delta"],
                gamma=row["gamma"],
                theta=row["theta"],
                vega=row["vega"],
                iv=row["iv"],
                timestamp=row["timestamp"],
            )

    async def save_pnl_metrics(self, pnl: PnLMetrics) -> None:
        """Persist a P&L snapshot."""
        async with self._db.session() as db:
            await db.execute(
                text(
                    "INSERT INTO pnl_history ("
                    "   pnl_id, position_id, realized_pnl, unrealized_pnl, pnl_percent, r_multiple, "
                    "   mfe, mae, drawdown, peak_profit, timestamp"
                    ") VALUES ("
                    "   :pnl_id, :pid, :realized, :unrealized, :percent, :r_mult, "
                    "   :mfe, :mae, :drawdown, :peak, :timestamp"
                    ")"
                ),
                {
                    "pnl_id": str(pnl.pnl_id),
                    "pid": str(pnl.position_id),
                    "realized": pnl.realized_pnl,
                    "unrealized": pnl.unrealized_pnl,
                    "percent": pnl.pnl_percent,
                    "r_mult": pnl.r_multiple,
                    "mfe": pnl.mfe,
                    "mae": pnl.mae,
                    "drawdown": pnl.drawdown,
                    "peak": pnl.peak_profit,
                    "timestamp": pnl.timestamp,
                },
            )
            await db.commit()

    async def save_sl_history(self, item: StopLossHistoryItem) -> None:
        """Persist a stop-loss adjustment record."""
        async with self._db.session() as db:
            await db.execute(
                text(
                    "INSERT INTO stoploss_history ("
                    "   sl_id, position_id, old_sl, new_sl, reason, timestamp"
                    ") VALUES ("
                    "   :sl_id, :pid, :old_sl, :new_sl, :reason, :timestamp"
                    ")"
                ),
                {
                    "sl_id": str(item.sl_id),
                    "pid": str(item.position_id),
                    "old_sl": item.old_sl,
                    "new_sl": item.new_sl,
                    "reason": item.reason,
                    "timestamp": item.timestamp,
                },
            )
            await db.commit()

    async def save_trailing_history(self, item: TrailingHistoryItem) -> None:
        """Persist trailing stop analysis record."""
        async with self._db.session() as db:
            await db.execute(
                text(
                    "INSERT INTO trailing_history ("
                    "   trailing_id, position_id, atr, volatility, trend_strength, sl_moved, timestamp"
                    ") VALUES ("
                    "   :tr_id, :pid, :atr, :volatility, :trend, :moved, :timestamp"
                    ")"
                ),
                {
                    "tr_id": str(item.trailing_id),
                    "pid": str(item.position_id),
                    "atr": item.atr,
                    "volatility": item.volatility,
                    "trend": item.trend_strength,
                    "moved": item.sl_moved,
                    "timestamp": item.timestamp,
                },
            )
            await db.commit()

    async def save_exit_history(self, item: ExitHistoryItem) -> None:
        """Persist exit analysis records."""
        async with self._db.session() as db:
            await db.execute(
                text(
                    "INSERT INTO exit_history ("
                    "   exit_id, position_id, exit_trigger, reason, timestamp"
                    ") VALUES ("
                    "   :ex_id, :pid, :trigger, :reason, :timestamp"
                    ")"
                ),
                {
                    "ex_id": str(item.exit_id),
                    "pid": str(item.position_id),
                    "trigger": item.exit_trigger,
                    "reason": item.reason,
                    "timestamp": item.timestamp,
                },
            )
            await db.commit()

    async def save_scale_in_history(self, item: ScaleInHistoryItem) -> None:
        """Persist scaling in records."""
        async with self._db.session() as db:
            await db.execute(
                text(
                    "INSERT INTO scale_in_history ("
                    "   scale_id, position_id, added_qty, execution_request_id, average_price, timestamp"
                    ") VALUES ("
                    "   :sc_id, :pid, :qty, :req_id, :price, :timestamp"
                    ")"
                ),
                {
                    "sc_id": str(item.scale_id),
                    "pid": str(item.position_id),
                    "qty": item.added_qty,
                    "req_id": str(item.execution_request_id),
                    "price": item.average_price,
                    "timestamp": item.timestamp,
                },
            )
            await db.commit()

    # ------------------------------------------------------------------
    # Published Events Logger
    # ------------------------------------------------------------------

    async def save_event(self, event_name: str, correlation_id: UUID, payload: dict) -> None:
        """Persist a published event envelope to position_events database table."""
        async with self._db.session() as db:
            await db.execute(
                text(
                    "INSERT INTO position_events (event_id, event_name, correlation_id, payload_json, published_at) "
                    "VALUES (:ev_id, :name, :cid, :payload, :timestamp)"
                ),
                {
                    "ev_id": str(UUID(int=0) if correlation_id is None else correlation_id),  # Mock uuid if None
                    "name": event_name,
                    "cid": str(correlation_id),
                    "payload": json.dumps(payload),
                    "timestamp": datetime.now(UTC),
                },
            )
            await db.commit()


# ------------------------------------------------------------------
# Row Parsing Helpers
# ------------------------------------------------------------------

def _row_to_position(row) -> ActivePosition:
    return ActivePosition(
        position_id=UUID(row["position_id"]) if isinstance(row["position_id"], str) else row["position_id"],
        correlation_id=UUID(row["correlation_id"]) if isinstance(row["correlation_id"], str) else row["correlation_id"],
        symbol=row["symbol"],
        option_type=row["option_type"],
        strike_price=row["strike_price"],
        entry_price=row["entry_price"],
        current_price=row["current_price"],
        quantity=row["quantity"],
        entry_time=row["entry_time"],
        initial_stop_loss=row["initial_stop_loss"],
        current_stop_loss=row["current_stop_loss"],
        target_1=row["target_1"],
        target_2=row["target_2"],
        pnl=row["pnl"],
        pnl_percent=row["pnl_percent"],
        status=PositionStatus(row["status"]),
        highest_price_since_entry=row["highest_price_since_entry"],
        lowest_price_since_entry=row["lowest_price_since_entry"],
        exit_price=row["exit_price"],
        exit_time=row["exit_time"],
        exit_reason=row["exit_reason"],
    )
