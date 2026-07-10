"""Order persistence repository."""

from uuid import UUID

from sqlalchemy import select

from backend.app.core.database.manager import DatabaseManager
from backend.app.core.database.models import OrderRecord
from backend.app.modules.broker.domain.entities import BrokerOrder, OrderSide, OrderStatus, OrderType


def _order_from_record(rec: OrderRecord) -> BrokerOrder:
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
    """Persistence boundary for broker orders."""

    def __init__(self, database_manager: DatabaseManager) -> None:
        self._database_manager = database_manager

    async def save(self, order: BrokerOrder) -> None:
        """Persist a broker order."""
        async with self._database_manager.session() as session:
            record = OrderRecord(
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

    async def get_by_correlation_id(self, correlation_id: UUID) -> list[BrokerOrder]:
        """Retrieve all orders for a given correlation ID."""
        async with self._database_manager.session() as session:
            result = await session.execute(
                select(OrderRecord)
                .where(OrderRecord.correlation_id == correlation_id)
                .order_by(OrderRecord.created_at.desc())
            )
            return [_order_from_record(r) for r in result.scalars().all()]

    async def get_by_broker_order_id(self, broker_order_id: str) -> BrokerOrder | None:
        """Retrieve an order by its broker-assigned ID."""
        async with self._database_manager.session() as session:
            result = await session.execute(
                select(OrderRecord)
                .where(OrderRecord.broker_order_id == broker_order_id)
                .limit(1)
            )
            record = result.scalar_one_or_none()
            return _order_from_record(record) if record else None
