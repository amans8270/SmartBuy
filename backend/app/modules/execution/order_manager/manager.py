"""Order manager handling low-level order operations and fill calculations."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Optional
from uuid import UUID, uuid4

import structlog

from backend.app.modules.broker.connections.base import BrokerConnection
from backend.app.modules.broker.domain.entities import BrokerOrder
from backend.app.modules.broker.domain.entities import OrderSide as BrokerOrderSide
from backend.app.modules.broker.domain.entities import OrderType as BrokerOrderType
from backend.app.modules.execution.domain.entities import Order, OrderFill
from backend.app.modules.execution.domain.exceptions import ExecutionException
from backend.app.modules.execution.repositories.execution_repository import ExecutionRepository
from backend.app.modules.execution.services.ws_broadcaster import execution_ws_manager

logger = structlog.get_logger(__name__)


class OrderManager:
    """Manages creation, execution, updates, and fill aggregation of individual orders."""

    def __init__(
        self,
        repository: ExecutionRepository,
        broker_connection: BrokerConnection,
        settings=None,
    ) -> None:
        self._repo = repository
        self._broker = broker_connection
        self._settings = settings

    def _assert_order_allowed(self, *, symbol: str, quantity: int, direction: str) -> None:
        if not symbol or symbol.upper() == "UNKNOWN":
            raise ExecutionException("Order rejected: symbol is required")
        if quantity is None or int(quantity) <= 0:
            raise ExecutionException("Order rejected: quantity must be a positive integer")
        if not direction:
            raise ExecutionException("Order rejected: direction is required")
        if self._settings is not None and not self._settings.allows_broker_orders:
            raise ExecutionException(
                "Order rejected: broker orders disabled "
                f"(broker_mode={self._settings.broker_mode}, "
                f"account_mode={self._settings.constitution_account_mode})"
            )
        if self._settings is not None:
            broker = (self._settings.broker_mode or "").upper()
            account = (self._settings.constitution_account_mode or "").upper()
            if broker in {"LIVE", "UPSTOX"} and account != "LIVE":
                raise ExecutionException(
                    "Order rejected: LIVE broker requires constitution_account_mode=LIVE"
                )

    async def submit_order(
        self,
        *,
        execution_id: UUID,
        correlation_id: UUID,
        symbol: str,
        direction: str,
        quantity: int,
        order_type: str,
        price: Optional[float] = None,
        trigger_price: Optional[float] = None,
    ) -> Order:
        """Constructs and submits order request to the Broker Integration Layer."""
        self._assert_order_allowed(symbol=symbol, quantity=quantity, direction=direction)

        # Convert enums to broker adapter enums
        try:
            broker_side = BrokerOrderSide(direction.upper())
        except ValueError:
            broker_side = BrokerOrderSide.BUY if direction.upper() == "BUY" else BrokerOrderSide.SELL

        try:
            broker_type = BrokerOrderType(order_type.upper())
        except ValueError:
            if "SL" in order_type.upper():
                broker_type = BrokerOrderType.SL
            else:
                broker_type = BrokerOrderType.MARKET

        broker_order = BrokerOrder(
            correlation_id=correlation_id,
            symbol=symbol,
            direction=broker_side,
            order_type=broker_type,
            quantity=int(quantity),
            price=price or 0.0,
            trigger_price=trigger_price,
        )

        logger.info(
            "submitting_order_to_broker",
            correlation_id=str(correlation_id),
            symbol=symbol,
            direction=direction,
            quantity=quantity,
        )

        # Create local order entity in database first in CREATED status
        local_order = Order(
            correlation_id=correlation_id,
            symbol=symbol,
            direction=direction,
            order_type=order_type,
            quantity=quantity,
            price=price or 0.0,
            trigger_price=trigger_price,
            status="CREATED",
        )
        await self._repo.save_order(local_order)

        try:
            response = await self._broker.place_order(broker_order)
            # Update order with broker details
            local_order = local_order.model_copy(
                update={
                    "broker_order_id": response.broker_order_id,
                    "status": response.status.value if hasattr(response.status, "value") else str(response.status),
                }
            )
            await self._repo.save_order(local_order)
            await execution_ws_manager.broadcast_event(
                execution_id,
                correlation_id,
                "OrderSubmitted",
                local_order.status,
                f"Broker order placed with status {local_order.status}."
            )

            # If filled immediately (e.g. mock MARKET order), record a fill
            if local_order.status == "FILLED":
                fill = OrderFill(
                    order_id=local_order.order_id,
                    execution_id=execution_id,
                    broker_order_id=response.broker_order_id or "MOCK-FILL",
                    fill_price=local_order.price,
                    fill_quantity=quantity,
                )
                await self._repo.save_fill(fill)
                local_order = local_order.model_copy(
                    update={
                        "filled_quantity": quantity,
                        "filled_price": local_order.price,
                    }
                )
                await self._repo.save_order(local_order)

            return local_order
        except Exception as exc:
            logger.error("broker_order_submission_failed", error=str(exc), correlation_id=str(correlation_id))
            local_order = local_order.model_copy(
                update={
                    "status": "FAILED",
                }
            )
            await self._repo.save_order(local_order)
            raise ExecutionException(f"Broker order placement failed: {str(exc)}")

    async def process_fill(self, broker_order_id: str, fill_price: float, fill_quantity: int) -> Order:
        """Processes a new execution fill, updates averages, and checks if order is completed."""
        order = await self._repo.get_order_by_broker_id(broker_order_id)
        if not order:
            raise ExecutionException(f"Order not found for broker_order_id {broker_order_id}.")

        # 1. Save new fill
        fill = OrderFill(
            order_id=order.order_id,
            execution_id=UUID(order.broker_order_id) if hasattr(order, "execution_id") else order.order_id, # Fallback
            broker_order_id=broker_order_id,
            fill_price=fill_price,
            fill_quantity=fill_quantity,
        )
        await self._repo.save_fill(fill)

        # 2. Retrieve all fills to calculate aggregate filled quantity and average price
        fills = await self._repo.get_fills_for_order(order.order_id)
        total_filled = sum(f.fill_quantity for f in fills)
        total_value = sum(f.fill_price * f.fill_quantity for f in fills)
        avg_price = total_value / total_filled if total_filled > 0 else 0.0

        # Check if fully filled
        new_status = "PENDING"
        if total_filled >= order.quantity:
            new_status = "FILLED"
        elif total_filled > 0:
            new_status = "PARTIALLY_FILLED"

        # 3. Update order in database
        updated_order = order.model_copy(
            update={
                "status": new_status,
                "filled_quantity": total_filled,
                "filled_price": avg_price,
            }
        )
        await self._repo.save_order(updated_order)
        await execution_ws_manager.broadcast_event(
            updated_order.order_id,
            updated_order.correlation_id,
            "OrderFilled" if new_status == "FILLED" else "OrderPartiallyFilled",
            new_status,
            f"Processed fill of {fill_quantity} shares. Total filled: {total_filled} at avg price {avg_price}."
        )
        logger.info(
            "order_fill_processed",
            order_id=str(order.order_id),
            broker_order_id=broker_order_id,
            fill_qty=fill_quantity,
            total_filled=total_filled,
            avg_price=avg_price,
            status=new_status,
        )
        return updated_order

    async def cancel_order(self, order_id: UUID) -> bool:
        """Send order cancellation to the broker."""
        order = await self._repo.get_order(order_id)
        if not order:
            raise ExecutionException(f"Order {order_id} not found.")

        if not order.broker_order_id:
            raise ExecutionException(f"Order {order_id} has no broker order ID assigned.")

        try:
            success = await self._broker.cancel_order(order.broker_order_id)
            if success:
                updated = order.model_copy(
                    update={
                        "status": "CANCELLED",
                    }
                )
                await self._repo.save_order(updated)
                logger.info("order_cancellation_confirmed", order_id=str(order_id), broker_order_id=order.broker_order_id)
                return True
            return False
        except Exception as exc:
            logger.error("order_cancellation_failed", order_id=str(order_id), error=str(exc))
            raise ExecutionException(f"Cancellation request failed: {str(exc)}")
