"""Persistence repository for the Execution Engine."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Optional
from uuid import UUID

import structlog
from sqlalchemy import text

from backend.app.core.database.manager import DatabaseManager
from backend.app.modules.execution.domain.entities import (
    ExecutionHistoryItem,
    ExecutionLock,
    ExecutionSession,
    ExecutionStatus,
    Order,
    OrderFill,
)

logger = structlog.get_logger(__name__)


class ExecutionRepository:
    """Manages database persistence of ExecutionSessions, orders, fills, and locks."""

    def __init__(self, database_manager: DatabaseManager) -> None:
        self._db = database_manager

    # ------------------------------------------------------------------
    # Session Persistence
    # ------------------------------------------------------------------

    async def save_session(self, session: ExecutionSession) -> None:
        """Create or update an execution session record."""
        async with self._db.session() as db:
            existing = await db.execute(
                text("SELECT execution_id FROM execution_sessions WHERE execution_id = :eid"),
                {"eid": str(session.execution_id)},
            )
            row = existing.fetchone()

            params = {
                "eid": str(session.execution_id),
                "tid": str(session.trade_id),
                "cid": str(session.correlation_id),
                "status": session.status.value,
                "symbol": session.symbol,
                "direction": session.direction,
                "quantity": session.quantity,
                "order_type": session.order_type,
                "price": session.price,
                "trigger_price": session.trigger_price,
                "retry_count": session.retry_count,
                "idempotency_key": session.idempotency_key,
                "created_at": session.created_at,
                "updated_at": session.updated_at,
            }

            if row is None:
                await db.execute(
                    text(
                        "INSERT INTO execution_sessions ("
                        "   execution_id, trade_id, correlation_id, status, symbol, direction, "
                        "   quantity, order_type, price, trigger_price, retry_count, idempotency_key, "
                        "   created_at, updated_at"
                        ") VALUES ("
                        "   :eid, :tid, :cid, :status, :symbol, :direction, "
                        "   :quantity, :order_type, :price, :trigger_price, :retry_count, :idempotency_key, "
                        "   :created_at, :updated_at"
                        ")"
                    ),
                    params,
                )
            else:
                await db.execute(
                    text(
                        "UPDATE execution_sessions SET "
                        "   status = :status, "
                        "   retry_count = :retry_count, "
                        "   updated_at = :updated_at "
                        "WHERE execution_id = :eid"
                    ),
                    {
                        "status": session.status.value,
                        "retry_count": session.retry_count,
                        "updated_at": session.updated_at,
                        "eid": str(session.execution_id),
                    },
                )
            await db.commit()

    async def get_session(self, execution_id: UUID) -> Optional[ExecutionSession]:
        """Fetch an execution session by ID."""
        async with self._db.session() as db:
            result = await db.execute(
                text("SELECT * FROM execution_sessions WHERE execution_id = :eid"),
                {"eid": str(execution_id)},
            )
            row = result.mappings().fetchone()
            if not row:
                return None
            return _row_to_session(row)

    async def get_session_by_correlation(self, correlation_id: UUID) -> Optional[ExecutionSession]:
        """Fetch an execution session by correlation ID."""
        async with self._db.session() as db:
            result = await db.execute(
                text("SELECT * FROM execution_sessions WHERE correlation_id = :cid"),
                {"cid": str(correlation_id)},
            )
            row = result.mappings().fetchone()
            if not row:
                return None
            return _row_to_session(row)

    async def get_all_sessions(self, limit: int = 50, offset: int = 0) -> list[ExecutionSession]:
        """Fetch all execution sessions with pagination."""
        async with self._db.session() as db:
            result = await db.execute(
                text("SELECT * FROM execution_sessions ORDER BY created_at DESC LIMIT :limit OFFSET :offset"),
                {"limit": limit, "offset": offset},
            )
            rows = result.mappings().fetchall()
            return [_row_to_session(row) for row in rows]

    # ------------------------------------------------------------------
    # Order Persistence (using existing core 'orders' table)
    # ------------------------------------------------------------------

    async def save_order(self, order: Order) -> None:
        """Create or update an order record in the central orders table."""
        async with self._db.session() as db:
            existing = await db.execute(
                text("SELECT order_id FROM orders WHERE order_id = :oid"),
                {"oid": str(order.order_id)},
            )
            row = existing.fetchone()

            params = {
                "oid": str(order.order_id),
                "cid": str(order.correlation_id),
                "symbol": order.symbol,
                "direction": order.direction,
                "order_type": order.order_type,
                "quantity": order.quantity,
                "price": order.price,
                "trigger_price": order.trigger_price,
                "boid": order.broker_order_id,
                "status": order.status,
                "filled_price": order.filled_price,
                "filled_quantity": order.filled_quantity,
                "tag": order.tag,
                "created_at": order.created_at,
            }

            if row is None:
                await db.execute(
                    text(
                        "INSERT INTO orders ("
                        "   order_id, correlation_id, symbol, direction, order_type, quantity, "
                        "   price, trigger_price, broker_order_id, status, filled_price, filled_quantity, tag, created_at"
                        ") VALUES ("
                        "   :oid, :cid, :symbol, :direction, :order_type, :quantity, "
                        "   :price, :trigger_price, :boid, :status, :filled_price, :filled_quantity, :tag, :created_at"
                        ")"
                    ),
                    params,
                )
            else:
                await db.execute(
                    text(
                        "UPDATE orders SET "
                        "   broker_order_id = :boid, "
                        "   status = :status, "
                        "   filled_price = :filled_price, "
                        "   filled_quantity = :filled_quantity "
                        "WHERE order_id = :oid"
                    ),
                    {
                        "boid": order.broker_order_id,
                        "status": order.status,
                        "filled_price": order.filled_price,
                        "filled_quantity": order.filled_quantity,
                        "oid": str(order.order_id),
                    },
                )
            await db.commit()

    async def get_order(self, order_id: UUID) -> Optional[Order]:
        """Fetch an order by ID."""
        async with self._db.session() as db:
            result = await db.execute(
                text("SELECT * FROM orders WHERE order_id = :oid"),
                {"oid": str(order_id)},
            )
            row = result.mappings().fetchone()
            if not row:
                return None
            return _row_to_order(row)

    async def get_order_by_broker_id(self, broker_order_id: str) -> Optional[Order]:
        """Fetch an order by its broker order ID."""
        async with self._db.session() as db:
            result = await db.execute(
                text("SELECT * FROM orders WHERE broker_order_id = :boid"),
                {"boid": broker_order_id},
            )
            row = result.mappings().fetchone()
            if not row:
                return None
            return _row_to_order(row)

    async def get_orders_for_execution(self, execution_id: UUID) -> list[Order]:
        """Fetch all orders associated with a given execution session's correlation ID."""
        # Find session first to get correlation_id
        session = await self.get_session(execution_id)
        if not session:
            return []

        async with self._db.session() as db:
            result = await db.execute(
                text("SELECT * FROM orders WHERE correlation_id = :cid ORDER BY created_at ASC"),
                {"cid": str(session.correlation_id)},
            )
            rows = result.mappings().fetchall()
            return [_row_to_order(row) for row in rows]

    async def get_all_orders(self, limit: int = 50, offset: int = 0) -> list[Order]:
        """Fetch all orders with pagination."""
        async with self._db.session() as db:
            result = await db.execute(
                text("SELECT * FROM orders ORDER BY created_at DESC LIMIT :limit OFFSET :offset"),
                {"limit": limit, "offset": offset},
            )
            rows = result.mappings().fetchall()
            return [_row_to_order(row) for row in rows]

    # ------------------------------------------------------------------
    # Fills Persistence
    # ------------------------------------------------------------------

    async def save_fill(self, fill: OrderFill) -> None:
        """Save a new order fill record."""
        async with self._db.session() as db:
            await db.execute(
                text(
                    "INSERT INTO order_fills ("
                    "   fill_id, order_id, execution_id, broker_order_id, fill_price, fill_quantity, filled_at"
                    ") VALUES ("
                    "   :fid, :oid, :eid, :boid, :price, :quantity, :filled_at"
                    ")"
                ),
                {
                    "fid": str(fill.fill_id),
                    "oid": str(fill.order_id),
                    "eid": str(fill.execution_id),
                    "boid": fill.broker_order_id,
                    "price": fill.fill_price,
                    "quantity": fill.fill_quantity,
                    "filled_at": fill.filled_at,
                },
            )
            await db.commit()

    async def get_fills_for_order(self, order_id: UUID) -> list[OrderFill]:
        """Fetch all fill records for a given order ID."""
        async with self._db.session() as db:
            result = await db.execute(
                text("SELECT * FROM order_fills WHERE order_id = :oid ORDER BY filled_at ASC"),
                {"oid": str(order_id)},
            )
            rows = result.mappings().fetchall()
            return [_row_to_fill(row) for row in rows]

    # ------------------------------------------------------------------
    # Transition History Persistence
    # ------------------------------------------------------------------

    async def save_history(self, item: ExecutionHistoryItem) -> None:
        """Save a status transition record."""
        async with self._db.session() as db:
            await db.execute(
                text(
                    "INSERT INTO execution_history ("
                    "   history_id, execution_id, correlation_id, old_status, new_status, transitioned_at"
                    ") VALUES ("
                    "   :hid, :eid, :cid, :old_status, :new_status, :transitioned_at"
                    ")"
                ),
                {
                    "hid": str(item.history_id),
                    "eid": str(item.execution_id),
                    "cid": str(item.correlation_id),
                    "old_status": item.old_status,
                    "new_status": item.new_status,
                    "transitioned_at": item.transitioned_at,
                },
            )
            await db.commit()

    async def get_history(self, execution_id: UUID) -> list[ExecutionHistoryItem]:
        """Fetch all transition history items for a given execution ID."""
        async with self._db.session() as db:
            result = await db.execute(
                text("SELECT * FROM execution_history WHERE execution_id = :eid ORDER BY transitioned_at ASC"),
                {"eid": str(execution_id)},
            )
            rows = result.mappings().fetchall()
            return [_row_to_history(row) for row in rows]

    # ------------------------------------------------------------------
    # Locks persistence (database fallback / secondary safety checks)
    # ------------------------------------------------------------------

    async def acquire_lock(self, lock: ExecutionLock) -> bool:
        """Acquire db-backed execution lock. Returns True if successful, False if already locked."""
        async with self._db.session() as db:
            try:
                # First delete any expired lock
                await db.execute(
                    text("DELETE FROM execution_locks WHERE correlation_id = :cid AND expires_at <= :now"),
                    {"cid": str(lock.correlation_id), "now": datetime.now(UTC)},
                )

                # Now attempt to insert new lock
                await db.execute(
                    text(
                        "INSERT INTO execution_locks (lock_id, execution_id, correlation_id, acquired_at, expires_at) "
                        "VALUES (:lid, :eid, :cid, :acquired_at, :expires_at)"
                    ),
                    {
                        "lid": str(lock.lock_id),
                        "eid": str(lock.execution_id),
                        "cid": str(lock.correlation_id),
                        "acquired_at": lock.acquired_at,
                        "expires_at": lock.expires_at,
                    },
                )
                await db.commit()
                return True
            except Exception:
                await db.rollback()
                return False

    async def release_lock(self, correlation_id: UUID) -> None:
        """Release the database lock for this correlation ID."""
        async with self._db.session() as db:
            await db.execute(
                text("DELETE FROM execution_locks WHERE correlation_id = :cid"),
                {"cid": str(correlation_id)},
            )
            await db.commit()

    async def get_lock(self, correlation_id: UUID) -> Optional[ExecutionLock]:
        """Fetch active lock for correlation ID."""
        async with self._db.session() as db:
            result = await db.execute(
                text("SELECT * FROM execution_locks WHERE correlation_id = :cid AND expires_at > :now"),
                {"cid": str(correlation_id), "now": datetime.now(UTC)},
            )
            row = result.mappings().fetchone()
            if not row:
                return None
            return ExecutionLock(
                lock_id=UUID(row["lock_id"]) if isinstance(row["lock_id"], str) else row["lock_id"],
                execution_id=UUID(row["execution_id"]) if isinstance(row["execution_id"], str) else row["execution_id"],
                correlation_id=UUID(row["correlation_id"]) if isinstance(row["correlation_id"], str) else row["correlation_id"],
                acquired_at=row["acquired_at"],
                expires_at=row["expires_at"],
            )


# ------------------------------------------------------------------
# Row Parsing Helpers
# ------------------------------------------------------------------

def _row_to_session(row) -> ExecutionSession:
    return ExecutionSession(
        execution_id=UUID(row["execution_id"]) if isinstance(row["execution_id"], str) else row["execution_id"],
        trade_id=UUID(row["trade_id"]) if isinstance(row["trade_id"], str) else row["trade_id"],
        correlation_id=UUID(row["correlation_id"]) if isinstance(row["correlation_id"], str) else row["correlation_id"],
        status=ExecutionStatus(row["status"]),
        symbol=row["symbol"],
        direction=row["direction"],
        quantity=row["quantity"],
        order_type=row["order_type"],
        price=row["price"],
        trigger_price=row["trigger_price"],
        retry_count=row["retry_count"],
        idempotency_key=row["idempotency_key"],
        created_at=row["created_at"],
        updated_at=row["updated_at"],
    )


def _row_to_order(row) -> Order:
    return Order(
        order_id=UUID(row["order_id"]) if isinstance(row["order_id"], str) else row["order_id"],
        correlation_id=UUID(row["correlation_id"]) if isinstance(row["correlation_id"], str) else row["correlation_id"],
        symbol=row["symbol"],
        direction=row["direction"],
        order_type=row["order_type"],
        quantity=row["quantity"],
        price=row["price"] or 0.0,
        trigger_price=row["trigger_price"],
        broker_order_id=row["broker_order_id"],
        status=row["status"],
        filled_price=row["filled_price"],
        filled_quantity=row["filled_quantity"] or 0,
        tag=row["tag"] or "SmartBuy",
        created_at=row["created_at"],
    )


def _row_to_fill(row) -> OrderFill:
    return OrderFill(
        fill_id=UUID(row["fill_id"]) if isinstance(row["fill_id"], str) else row["fill_id"],
        order_id=UUID(row["order_id"]) if isinstance(row["order_id"], str) else row["order_id"],
        execution_id=UUID(row["execution_id"]) if isinstance(row["execution_id"], str) else row["execution_id"],
        broker_order_id=row["broker_order_id"],
        fill_price=row["fill_price"],
        fill_quantity=row["fill_quantity"],
        filled_at=row["filled_at"],
    )


def _row_to_history(row) -> ExecutionHistoryItem:
    return ExecutionHistoryItem(
        history_id=UUID(row["history_id"]) if isinstance(row["history_id"], str) else row["history_id"],
        execution_id=UUID(row["execution_id"]) if isinstance(row["execution_id"], str) else row["execution_id"],
        correlation_id=UUID(row["correlation_id"]) if isinstance(row["correlation_id"], str) else row["correlation_id"],
        old_status=row["old_status"],
        new_status=row["new_status"],
        transitioned_at=row["transitioned_at"],
    )
