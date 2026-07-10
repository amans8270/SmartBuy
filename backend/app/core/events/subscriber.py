"""RabbitMQ event subscriber base class."""

from __future__ import annotations

import asyncio
import inspect
import json
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Any, Protocol, cast

import structlog

from backend.app.core.config.settings import Settings
from backend.app.core.events.repositories import DeadLetterQueueRepository
from backend.app.core.rabbitmq.manager import RabbitMQManager
from backend.app.shared.events.domain_event import DomainEvent

logger = structlog.get_logger(__name__)

EventHandler = Callable[[DomainEvent], Awaitable[None] | None]

_HANDLER_EVENT_TYPE_ATTR = "__smartbuy_event_handler_type__"


class RabbitMQMessage(Protocol):
    """Small protocol for aio-pika incoming messages."""

    body: bytes
    message_id: str | None

    def ack(self) -> Awaitable[None] | None:
        """Acknowledge the message."""

    def nack(self, *, requeue: bool) -> Awaitable[None] | None:
        """Negatively acknowledge the message."""

    def reject(self, *, requeue: bool) -> Awaitable[None] | None:
        """Reject the message."""


@dataclass(frozen=True)
class HandlerRegistration:
    """A registered subscriber handler."""

    event_name: str
    event_type: type[DomainEvent]
    handler: EventHandler


def handle[HandlerT: Callable[..., object]](
    event_type: type[DomainEvent] | str,
) -> Callable[[HandlerT], HandlerT]:
    """Decorate an EventSubscriber method as a handler for an event type."""

    def decorator(func: HandlerT) -> HandlerT:
        setattr(func, _HANDLER_EVENT_TYPE_ATTR, event_type)
        return func

    return decorator


class EventSubscriber:
    """Base subscriber that consumes RabbitMQ events and dispatches handlers."""

    def __init__(
        self,
        rabbitmq_manager: RabbitMQManager,
        dead_letter_repository: DeadLetterQueueRepository,
        settings: Settings,
        *,
        module: str | None = None,
    ) -> None:
        self._rabbitmq_manager = rabbitmq_manager
        self._dead_letter_repository = dead_letter_repository
        self._settings = settings
        self._module = module
        self._handlers: dict[str, list[HandlerRegistration]] = {}
        self._retry_counts: dict[str, int] = {}
        self._queue: Any | None = None
        self._consumer_tag: str | None = None
        self._register_decorated_handlers()

    @property
    def module(self) -> str | None:
        """Return the processing module name."""

        return self._module

    @property
    def handlers(self) -> dict[str, list[HandlerRegistration]]:
        """Return registered handlers keyed by event name."""

        return self._handlers

    def register_handler(
        self,
        event_type: type[DomainEvent] | str,
        handler: EventHandler,
    ) -> None:
        """Register a handler for an event type or event name."""

        event_name, resolved_type = _resolve_event_type(event_type)
        self._handlers.setdefault(event_name, []).append(
            HandlerRegistration(
                event_name=event_name,
                event_type=resolved_type,
                handler=handler,
            ),
        )

    async def consume(self, module: str | None = None) -> None:
        """Declare queues and start consuming events for the module."""

        if module is not None:
            self._module = module
        if self._module is None:
            raise ValueError("Subscriber module is required before consuming")

        self._queue, _dlq = await self._rabbitmq_manager.declare_module_queues(self._module)
        self._consumer_tag = await self._queue.consume(self._on_message)
        logger.info(
            "event_subscriber_started",
            module=self._module,
            handler_count=sum(len(handlers) for handlers in self._handlers.values()),
        )

    async def stop(self) -> None:
        """Cancel the active RabbitMQ consumer."""

        if self._queue is not None and self._consumer_tag is not None:
            await self._queue.cancel(self._consumer_tag)
        self._consumer_tag = None
        self._queue = None

    async def dispatch(self, event: DomainEvent) -> None:
        """Route an event to all registered handlers."""

        registrations = self._handlers.get(event.event_name, [])
        if not registrations:
            logger.debug(
                "event_no_handler_registered",
                event_id=str(event.event_id),
                event_name=event.event_name,
                module=self._module,
            )
            return

        for registration in registrations:
            result = registration.handler(event)
            if inspect.isawaitable(result):
                await result

    async def _on_message(self, message: RabbitMQMessage) -> None:
        event: DomainEvent | None = None
        try:
            event = self.deserialize(message.body)
            await self.dispatch(event)
        except Exception as exc:
            await self._handle_failure(message, event, exc)
            return

        await _ack(message)
        if event is not None:
            self._retry_counts.pop(str(event.event_id), None)
            logger.info(
                "event_consumed",
                event_id=str(event.event_id),
                event_name=event.event_name,
                module=self._module,
            )

    def deserialize(self, body: bytes | bytearray | str) -> DomainEvent:
        """Deserialize a RabbitMQ message body into a domain event."""

        raw_event = json.loads(
            body.decode("utf-8") if isinstance(body, bytes | bytearray) else body,
        )
        if not isinstance(raw_event, dict):
            raise ValueError("Event body must decode to a JSON object")

        event_name = raw_event.get("event_name")
        registrations = self._handlers.get(event_name, []) if isinstance(event_name, str) else []
        event_type = registrations[0].event_type if registrations else DomainEvent
        if event_type is not DomainEvent:
            try:
                return event_type.model_validate(raw_event)
            except Exception:
                payload = raw_event.get("payload")
                if isinstance(payload, dict):
                    return event_type.model_validate({**raw_event, **payload})

        return DomainEvent.model_validate(_domain_event_fields(raw_event))

    async def _handle_failure(
        self,
        message: RabbitMQMessage,
        event: DomainEvent | None,
        exc: Exception,
    ) -> None:
        retry_key = str(event.event_id) if event else _message_retry_key(message)
        retry_count = self._retry_counts.get(retry_key, 0)
        module = self._module or "unknown"

        if event is not None and retry_count < self._settings.event_max_retries:
            self._retry_counts[retry_key] = retry_count + 1
            delay = min(
                self._settings.event_retry_base_delay_seconds * (2**retry_count),
                self._settings.event_retry_max_delay_seconds,
            )
            logger.warning(
                "event_processing_retry",
                event_id=str(event.event_id),
                event_name=event.event_name,
                module=module,
                retry_count=retry_count + 1,
                delay_seconds=delay,
                error=str(exc),
            )
            await asyncio.sleep(delay)
            await _nack(message, requeue=True)
            return

        if event is not None:
            failed_event = event.model_copy(
                update={
                    "metadata": {
                        **event.metadata,
                        "retry_count": retry_count,
                    },
                },
            )
            await self._dead_letter_repository.add_to_dlq(
                failed_event,
                reason=str(exc),
                module=module,
            )
            self._retry_counts.pop(retry_key, None)

        logger.exception(
            "event_processing_dead_lettered",
            module=module,
            retry_count=retry_count,
            error=str(exc),
        )
        await _nack(message, requeue=False)

    def _register_decorated_handlers(self) -> None:
        for _name, method in inspect.getmembers(self, predicate=callable):
            event_type = getattr(method, _HANDLER_EVENT_TYPE_ATTR, None)
            if event_type is not None:
                self.register_handler(event_type, cast(EventHandler, method))


def _resolve_event_type(event_type: type[DomainEvent] | str) -> tuple[str, type[DomainEvent]]:
    if isinstance(event_type, str):
        return event_type, DomainEvent

    event_name_field = event_type.model_fields.get("event_name")
    event_name = event_type.__name__
    if event_name_field is not None and isinstance(event_name_field.default, str):
        event_name = event_name_field.default
    return event_name, event_type


def _domain_event_fields(raw_event: dict[str, Any]) -> dict[str, Any]:
    return {
        field_name: raw_event[field_name]
        for field_name in DomainEvent.model_fields
        if field_name in raw_event
    }


def _message_retry_key(message: RabbitMQMessage) -> str:
    message_id = getattr(message, "message_id", None)
    if message_id:
        return str(message_id)
    return str(hash(getattr(message, "body", b"")))


async def _ack(message: RabbitMQMessage) -> None:
    result = message.ack()
    if inspect.isawaitable(result):
        await result


async def _nack(message: RabbitMQMessage, *, requeue: bool) -> None:
    nack = getattr(message, "nack", None)
    if nack is not None:
        result = nack(requeue=requeue)
    else:
        result = message.reject(requeue=requeue)
    if inspect.isawaitable(result):
        await result
