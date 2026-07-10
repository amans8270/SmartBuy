"""Replay simulation WebSocket router."""

import asyncio
from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, Depends, WebSocket, WebSocketDisconnect
import structlog
from typing_extensions import Annotated

from backend.app.core.dependency_injection.container import Container, get_container
from backend.app.modules.replay.domain.entities import ReplaySession

logger = structlog.get_logger(__name__)

router = APIRouter(tags=["replay-ws"])
ContainerDep = Annotated[Container, Depends(get_container)]


async def run_play_loop(websocket: WebSocket, session: ReplaySession) -> None:
    """Simulate streaming historical events down the WebSocket."""
    try:
        while True:
            if session.status == "PLAYING" and session.current_index < len(session.events):
                idx = session.current_index
                evt = session.events[idx]

                # Calculate inter-event delay (if index > 0)
                if idx > 0:
                    prev_evt = session.events[idx - 1]
                    try:
                        t1 = datetime.fromisoformat(prev_evt["timestamp"].replace("Z", "+00:00"))
                        t2 = datetime.fromisoformat(evt["timestamp"].replace("Z", "+00:00"))
                        delay = (t2 - t1).total_seconds() / session.speed
                        if delay > 0:
                            # Clamp delay to 5 seconds to avoid locking on overnight/weekend gaps
                            delay = min(5.0, delay)
                            await asyncio.sleep(delay)
                    except Exception:
                        pass

                # Re-check status in case it was paused during sleep
                if session.status != "PLAYING":
                    continue

                # Stream event directly to client (SAFETY: DO NOT publish to RabbitMQ)
                await websocket.send_json({"event": evt, "index": idx})
                session.current_index += 1

                if session.current_index >= len(session.events):
                    session.status = "FINISHED"
                    await websocket.send_json({"status": "FINISHED"})
            else:
                await asyncio.sleep(0.1)
    except Exception as exc:
        logger.debug("play_loop_interrupted", error=str(exc))


@router.websocket("/ws/replay/{session_id}")
async def ws_replay(
    websocket: WebSocket,
    session_id: UUID,
    container: ContainerDep,
) -> None:
    """Stream replay events to client with playback speed scaling."""
    session = container.replay_service.get_session(session_id)
    if not session:
        await websocket.close(code=1008, reason="Session not found")
        return

    await websocket.accept()
    logger.info("replay_ws_connected", session_id=str(session_id))

    play_task = asyncio.create_task(run_play_loop(websocket, session))

    try:
        while True:
            # Listen to control messages from frontend
            data = await websocket.receive_json()
            action = data.get("action")

            if action == "play":
                session.status = "PLAYING"
                if "speed" in data:
                    session.speed = float(data["speed"])
                logger.info("replay_play", session_id=str(session_id), speed=session.speed)

            elif action == "pause":
                session.status = "PAUSED"
                logger.info("replay_pause", session_id=str(session_id))

            elif action == "step_forward":
                session.status = "PAUSED"
                if session.current_index < len(session.events):
                    evt = session.events[session.current_index]
                    await websocket.send_json({"event": evt, "index": session.current_index})
                    session.current_index += 1
                logger.info("replay_step_forward", session_id=str(session_id), idx=session.current_index)

            elif action == "step_backward":
                session.status = "PAUSED"
                if session.current_index > 0:
                    session.current_index -= 1
                    evt = session.events[session.current_index]
                    await websocket.send_json({"event": evt, "index": session.current_index})
                logger.info("replay_step_backward", session_id=str(session_id), idx=session.current_index)

            elif action == "seek":
                session.status = "PAUSED"
                target_idx = int(data.get("index", 0))
                if 0 <= target_idx < len(session.events):
                    session.current_index = target_idx
                    evt = session.events[session.current_index]
                    await websocket.send_json({"event": evt, "index": session.current_index})
                logger.info("replay_seek", session_id=str(session_id), target=target_idx)

    except WebSocketDisconnect:
        logger.info("replay_ws_disconnected", session_id=str(session_id))
    finally:
        play_task.cancel()
        try:
            await play_task
        except asyncio.CancelledError:
            pass
