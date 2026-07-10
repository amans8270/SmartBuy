"""Broker OrderRepository implementation."""

from uuid import UUID
from typing import Optional
from sqlalchemy import select
from backend.app.core.database.manager import DatabaseManager
from backend.app.core.database.models import BrokerOrderRecord
from backend.app.modules.broker.domain.entities import BrokerOrder, OrderSide, OrderStatus, OrderType


def _order_from_record(rec: BrokerOrderRecord) -> BrokerOrder:
    return BrokerOrder(
        order_id=rec.order_id,
        correlation_id=rec.correlation_id,
        symbol=rec.symbol,
        direction=OrderSide(rec.direction),
        order_type=OrderType(rec.order_type),
        quantity=rec.quantity,
        price=rec.price,
        trigger_price=rec.trigger_price,
        broker_order_id=rec.broker_order_id,
        status=OrderStatus(rec.status),
        filled_price=rec.filled_price,
        filled_quantity=rec.filled_quantity,
        tag=rec.tag,
        created_at=rec.created_at,
    )


class OrderRepository:
    """Handles persistence of broker orders in broker_orders table."""

    def __init__(self, db_manager: DatabaseManager) -> None:
        self._db_manager = db_manager

    async def save(self, order: BrokerOrder) -> None:
        """Save or update broker order."""
        async with self._db_manager.session() as session:
            record = await session.get(BrokerOrderRecord, order.order_id)
            if record:
                record.status = order.status
                record.broker_order_id = order.broker_order_id
                record.filled_price = order.filled_price
                record.filled_quantity = order.filled_quantity
            else:
                record = BrokerOrderRecord(
                    order_id=order.order_id,
                    correlation_id=order.correlation_id,
                    symbol=order.symbol,
                    direction=order.direction,
                    order_type=order.order_type,
                    quantity=order.quantity,
                    price=order.price,
                    trigger_price=order.trigger_price,
                    broker_order_id=order.broker_order_id,
                    status=order.status,
                    filled_price=order.filled_price,
                    filled_quantity=order.filled_quantity,
                    tag=order.tag,
                    created_at=order.created_at,
                )
                session.add(record)
            await session.commit()

    async def get(self, order_id: UUID) -> Optional[BrokerOrder]:
        """Fetch by order UUID."""
        async with self._db_manager.session() as session:
            record = await session.get(BrokerOrderRecord, order_id)
            if record:
                return _order_from_record(record)
            return None

    async def get_by_broker_order_id(self, broker_order_id: str) -> Optional[BrokerOrder]:
        """Fetch by broker-assigned order ID string."""
        async with self._db_manager.session() as session:
            result = await session.execute(
                select(BrokerOrderRecord)
                .where(BrokerOrderRecord.broker_order_id == broker_order_id)
                .limit(1)
            )
            record = result.scalar_one_or_none()
            if record:
                return _order_from_record(record)
            return None

    async def get_all(self) -> list[BrokerOrder]:
        """Fetch all stored broker orders."""
        async with self._db_manager.session() as session:
            result = await session.execute(
                select(BrokerOrderRecord).order_by(BrokerOrderRecord.created_at.desc())
            )
            return [_order_from_record(r) for r in result.scalars().all()]
