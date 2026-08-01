"""OrderService implementation."""

from datetime import UTC, datetime
from typing import Optional
from uuid import UUID
import structlog
from backend.app.modules.broker.adapters.upstox_rest_client import UpstoxRestClient
from backend.app.modules.broker.domain.entities import BrokerOrder, OrderSide, OrderStatus, OrderType
from backend.app.modules.broker.exceptions import OrderRejectedException
from backend.app.modules.broker.repositories.order_repository import OrderRepository

logger = structlog.get_logger(__name__)


class OrderService:
    """Manages order submission, modification, cancellation, and local persistence."""

    def __init__(self, rest_client: UpstoxRestClient, repository: OrderRepository) -> None:
        self._rest_client = rest_client
        self._repository = repository

    async def place_order(self, order: BrokerOrder) -> BrokerOrder:
        """Place order with Upstox API and save state."""
        payload = {
            "quantity": order.quantity,
            "product": "I",  # Intraday
            "validity": "DAY",
            "price": order.price or 0.0,
            "tag": order.tag,
            "instrument_token": order.symbol,
            "order_type": order.order_type.value,
            "transaction_type": order.direction.value,
            "trigger_price": order.trigger_price or 0.0,
            "is_amo": False,
        }
        
        try:
            res = await self._rest_client.request("POST", "order/place", json=payload)
            if res.get("status") != "success":
                raise OrderRejectedException(f"Order placement failed: {res.get('errors')}")
                
            broker_order_id = res["data"]["order_id"]
            
            # Create updated order entity
            updated_order = BrokerOrder(
                order_id=order.order_id,
                correlation_id=order.correlation_id,
                symbol=order.symbol,
                direction=order.direction,
                order_type=order.order_type,
                quantity=order.quantity,
                price=order.price,
                trigger_price=order.trigger_price,
                broker_order_id=broker_order_id,
                status=OrderStatus.OPEN,
                tag=order.tag,
                created_at=order.created_at,
            )
            await self._repository.save(updated_order)
            return updated_order
            
        except Exception as ex:
            logger.error("Order placement encounter error", error=str(ex), order_id=str(order.order_id))
            # Save rejected order state
            failed_order = BrokerOrder(
                order_id=order.order_id,
                correlation_id=order.correlation_id,
                symbol=order.symbol,
                direction=order.direction,
                order_type=order.order_type,
                quantity=order.quantity,
                price=order.price,
                trigger_price=order.trigger_price,
                status=OrderStatus.REJECTED,
                tag=order.tag,
                created_at=order.created_at,
            )
            await self._repository.save(failed_order)
            raise ex

    async def modify_order(
        self,
        broker_order_id: str,
        quantity: int,
        price: Optional[float] = None,
        trigger_price: Optional[float] = None,
    ) -> BrokerOrder:
        """Modify an existing open order on Upstox."""
        local_order = await self._repository.get_by_broker_order_id(broker_order_id)
        if not local_order:
            raise OrderRejectedException(f"No local record found for broker order ID: {broker_order_id}")
            
        payload = {
            "order_id": broker_order_id,
            "quantity": quantity,
            "price": price or 0.0,
            "trigger_price": trigger_price or 0.0,
            "order_type": local_order.order_type.value,
            "validity": "DAY",
        }
        
        res = await self._rest_client.request("PUT", "order/modify", json=payload)
        if res.get("status") != "success":
            raise OrderRejectedException(f"Order modification failed: {res.get('errors')}")
            
        # Update local persistence status
        modified_order = BrokerOrder(
            order_id=local_order.order_id,
            correlation_id=local_order.correlation_id,
            symbol=local_order.symbol,
            direction=local_order.direction,
            order_type=local_order.order_type,
            quantity=quantity,
            price=price if price is not None else local_order.price,
            trigger_price=trigger_price if trigger_price is not None else local_order.trigger_price,
            broker_order_id=broker_order_id,
            status=OrderStatus.OPEN,
            tag=local_order.tag,
            created_at=local_order.created_at,
        )
        await self._repository.save(modified_order)
        return modified_order

    async def cancel_order(self, broker_order_id: str) -> bool:
        """Cancel an open order on Upstox."""
        local_order = await self._repository.get_by_broker_order_id(broker_order_id)
        if not local_order:
            raise OrderRejectedException(f"No local record found for broker order ID: {broker_order_id}")
            
        res = await self._rest_client.request(
            "DELETE", "order/cancel", params={"order_id": broker_order_id}
        )
        if res.get("status") != "success":
            raise OrderRejectedException(f"Order cancellation failed: {res.get('errors')}")
            
        # Update local status
        cancelled_order = BrokerOrder(
            order_id=local_order.order_id,
            correlation_id=local_order.correlation_id,
            symbol=local_order.symbol,
            direction=local_order.direction,
            order_type=local_order.order_type,
            quantity=local_order.quantity,
            price=local_order.price,
            trigger_price=local_order.trigger_price,
            broker_order_id=broker_order_id,
            status=OrderStatus.CANCELLED,
            tag=local_order.tag,
            created_at=local_order.created_at,
        )
        await self._repository.save(cancelled_order)
        return True

    async def get_order(self, broker_order_id: str) -> BrokerOrder:
        """Query Upstox for details of a specific order."""
        res = await self._rest_client.request("GET", f"order/history", params={"order_id": broker_order_id})
        # Upstox history returns list of modifications, find primary
        history_list = res.get("data", [])
        if not history_list:
            raise OrderRejectedException(f"Order not found in history for broker ID: {broker_order_id}")
            
        order_detail = history_list[0]
        local_order = await self._repository.get_by_broker_order_id(broker_order_id)
        
        status_str = order_detail.get("status", "open").upper()
        status_map = {
            "COMPLETE": OrderStatus.FILLED,
            "REJECTED": OrderStatus.REJECTED,
            "CANCELLED": OrderStatus.CANCELLED,
        }
        mapped_status = status_map.get(status_str, OrderStatus.OPEN)
        
        correlation_id = local_order.correlation_id if local_order else UUID("00000000-0000-0000-0000-000000000000")
        order_id = local_order.order_id if local_order else UUID("00000000-0000-0000-0000-000000000000")
        tag = local_order.tag if local_order else "SmartBuy"
        created_at = local_order.created_at if local_order else order_detail.get("order_timestamp")
        
        api_order = BrokerOrder(
            order_id=order_id,
            correlation_id=correlation_id,
            symbol=order_detail.get("instrument_token"),
            direction=OrderSide(order_detail.get("transaction_type")),
            order_type=OrderType(order_detail.get("order_type")),
            quantity=int(order_detail.get("quantity", 0)),
            price=float(order_detail.get("price", 0.0)) if order_detail.get("price") else None,
            trigger_price=float(order_detail.get("trigger_price", 0.0)) if order_detail.get("trigger_price") else None,
            broker_order_id=broker_order_id,
            status=mapped_status,
            filled_price=float(order_detail.get("average_price", 0.0)) if order_detail.get("average_price") else None,
            filled_quantity=int(order_detail.get("filled_quantity", 0)),
            tag=tag,
            created_at=created_at,
        )
        await self._repository.save(api_order)
        return api_order

    async def get_orders(self) -> list[BrokerOrder]:
        """Fetch all orders from current session."""
        res = await self._rest_client.request("GET", "order/retrieve-all")
        orders_list = res.get("data", [])
        
        results = []
        for o in orders_list:
            broker_order_id = o.get("order_id")
            local = await self._repository.get_by_broker_order_id(broker_order_id)
            
            status_str = o.get("status", "open").upper()
            status_map = {
                "COMPLETE": OrderStatus.FILLED,
                "REJECTED": OrderStatus.REJECTED,
                "CANCELLED": OrderStatus.CANCELLED,
            }
            mapped_status = status_map.get(status_str, OrderStatus.OPEN)
            
            order = BrokerOrder(
                order_id=local.order_id if local else UUID("00000000-0000-0000-0000-000000000000"),
                correlation_id=local.correlation_id if local else UUID("00000000-0000-0000-0000-000000000000"),
                symbol=o.get("instrument_token"),
                direction=OrderSide(o.get("transaction_type")),
                order_type=OrderType(o.get("order_type")),
                quantity=int(o.get("quantity", 0)),
                price=float(o.get("price")) if o.get("price") else None,
                trigger_price=float(o.get("trigger_price")) if o.get("trigger_price") else None,
                broker_order_id=broker_order_id,
                status=mapped_status,
                filled_price=float(o.get("average_price")) if o.get("average_price") else None,
                filled_quantity=int(o.get("filled_quantity", 0)),
                tag=local.tag if local else "SmartBuy",
                created_at=local.created_at if local else datetime.now(UTC),
            )
            results.append(order)
        return results
