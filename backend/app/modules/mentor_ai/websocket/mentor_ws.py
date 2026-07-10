"""Mentor AI WebSocket endpoint."""

from uuid import UUID

from fastapi import APIRouter, WebSocket, WebSocketDisconnect
import structlog
from typing_extensions import Annotated

from backend.app.core.dependency_injection.container import Container, get_container

logger = structlog.get_logger(__name__)

router = APIRouter(tags=["mentor-ws"])


@router.websocket("/ws/mentor/{session_id}")
async def ws_mentor(
    websocket: WebSocket,
    session_id: UUID,
) -> None:
    """Provide a WebSocket chat interface to communicate with Mentor AI."""
    # Resolve container dynamically from app state
    container = getattr(websocket.app.state, "container", None)
    if not container:
        await websocket.close(code=1008, reason="Container not found")
        return

    await websocket.accept()
    logger.info("mentor_ws_connected", session_id=str(session_id))

    try:
        while True:
            # Client sends {"content": "my natural thoughts"}
            data = await websocket.receive_json()
            user_content = data.get("content")
            if not user_content:
                continue

            # Process message through service
            system_msg = await container.mentor_service.process_chat_message(
                session_id=session_id,
                user_message=user_content,
            )

            # Send back the system response ChatMessage
            await websocket.send_json(system_msg.model_dump(mode="json"))

    except WebSocketDisconnect:
        logger.info("mentor_ws_disconnected", session_id=str(session_id))
    except Exception as exc:
        logger.error("mentor_ws_error", session_id=str(session_id), error=str(exc))
        try:
            await websocket.close(code=1011, reason=str(exc))
        except Exception:
            pass
