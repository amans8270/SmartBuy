"""Translates system domain events into human-readable notifications."""

from typing import Any, Optional

from backend.app.modules.notification.domain.entities import Notification
from backend.app.modules.notification.domain.enums import NotificationPriority, NotificationType
from backend.app.shared.events.domain_event import DomainEvent


def _get_payload_dict(event: DomainEvent) -> dict[str, Any]:
    """Helper to safely extract the payload dictionary from a DomainEvent."""
    payload = getattr(event, "payload", {}) or {}
    if hasattr(payload, "model_dump"):
        return payload.model_dump()
    if isinstance(payload, dict):
        return payload
    return {}


def truncate(text: str, max_len: int = 200) -> str:
    """Truncate long strings with ellipsis."""
    if not text:
        return ""
    if len(text) <= max_len:
        return text
    return text[:max_len - 3] + "..."


class EventMapper:
    """Translates high-importance domain events into user notifications."""

    def map_event_to_notification(self, event: DomainEvent) -> Optional[Notification]:
        """Convert a domain event into a formatted, prioritized Notification object, or return None."""
        event_name = getattr(event, "event_name", type(event).__name__)

        # Ignore high-frequency tick/indicator updates
        if event_name in ("TickReceived", "IndicatorsCalculated", "EMAUpdated", "RSIUpdated", "MACDUpdated", "ATRUpdated", "SuperTrendUpdated"):
            return None

        payload = _get_payload_dict(event)

        # Merge event top-level attributes if not in payload
        for attr in ["symbol", "option_type", "reasoning", "decision", "reasons", "reason", "rejection_reason", "filled_price", "pnl", "signal_type"]:
            if attr not in payload and hasattr(event, attr):
                payload[attr] = getattr(event, attr)

        data = {"correlation_id": str(getattr(event, "correlation_id", "")), "payload": payload}

        if event_name == "DecisionCompleted":
            symbol = payload.get("symbol", "")
            option_type = payload.get("option_type", "Option")
            reasoning = payload.get("reasoning", payload.get("reason", ", ".join(payload.get("reasons", []))))
            truncated_msg = truncate(f"{symbol} {option_type} - {reasoning}")
            
            return Notification(
                type=NotificationType.APPROVAL_REQUIRED,
                title="Trade Awaiting Approval",
                message=truncated_msg,
                priority=NotificationPriority.HIGH,
                data=data,
            )

        elif event_name == "UserApproved":
            return Notification(
                type=NotificationType.USER_APPROVED,
                title="Approved",
                message="Order sending to broker...",
                priority=NotificationPriority.MEDIUM,
                data=data,
            )

        elif event_name in ("UserRejected", "DecisionRejected"):
            return Notification(
                type=NotificationType.USER_REJECTED,
                title="Rejected",
                message="Workflow stopped by user or AI Governor rejection.",
                priority=NotificationPriority.MEDIUM,
                data=data,
            )

        elif event_name == "ExecutionCompleted":
            price = payload.get("filled_price", 0.0)
            return Notification(
                type=NotificationType.ORDER_EXECUTED,
                title="Order Filled",
                message=f"Filled at {price}",
                priority=NotificationPriority.CRITICAL,
                data=data,
            )

        elif event_name == "PositionOpened":
            symbol = payload.get("symbol", "")
            price = payload.get("entry_price", 0.0)
            return Notification(
                type=NotificationType.POSITION_OPENED,
                title="Position Opened",
                message=f"Position opened for {symbol} at {price}",
                priority=NotificationPriority.HIGH,
                data=data,
            )

        elif event_name == "PositionClosed":
            pnl = payload.get("pnl", 0.0)
            return Notification(
                type=NotificationType.POSITION_CLOSED,
                title="Position Closed",
                message=f"Final P&L: ₹{pnl}",
                priority=NotificationPriority.HIGH,
                data=data,
            )

        elif event_name in ("ConstitutionRejected", "RiskRejected"):
            reason = payload.get("reason", payload.get("rejection_reason", "Pre-trade risk check failed"))
            return Notification(
                type=NotificationType.SYSTEM_ALERT,
                title="Trade Rejected",
                message=truncate(reason),
                priority=NotificationPriority.MEDIUM,
                data=data,
            )

        elif event_name == "StopLossMoved":
            old_sl = payload.get("old_stop_loss", 0.0)
            new_sl = payload.get("new_stop_loss", 0.0)
            reason = payload.get("reason", "")
            return Notification(
                type=NotificationType.STOP_LOSS_MOVED,
                title="Stop Loss Trailed",
                message=f"SL moved from {old_sl} to {new_sl}. Reason: {reason}",
                priority=NotificationPriority.MEDIUM,
                data=data,
            )

        elif event_name == "SignalDetected":
            symbol = payload.get("symbol", "")
            sig_type = payload.get("signal_type", "")
            return Notification(
                type=NotificationType.SIGNAL_DETECTED,
                title="Signal Detected",
                message=f"{sig_type} pattern matched on {symbol}",
                priority=NotificationPriority.LOW,
                data=data,
            )

        elif event_name in ("LLMFailoverOccurred", "LLMProviderError"):
            scope = payload.get("scope_name", "AI Model")
            failed_p = str(payload.get("failed_provider", "Provider")).title()
            failed_m = str(payload.get("failed_model", ""))
            err = str(payload.get("error_reason", "Provider error"))
            new_p = str(payload.get("new_provider", "Fallback")).title()
            new_m = str(payload.get("new_model", ""))

            title = f"AI Model Error ({scope})"
            msg = (
                f"{failed_p} ({failed_m}) failed for {scope}: {err}. "
                f"Switched to {new_p} ({new_m}). Click to manage LLM API keys in Settings."
            )
            data["link"] = "/settings"
            data["target"] = "settings"

            return Notification(
                type=NotificationType.SYSTEM_ALERT,
                title=title,
                message=truncate(msg, max_len=250),
                priority=NotificationPriority.HIGH,
                data=data,
            )

        return None
