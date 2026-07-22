"""REST endpoints and WebSocket router for the Market Regime Engine."""

import json
from typing import Annotated, List
from fastapi import APIRouter, Depends, HTTPException, WebSocket, WebSocketDisconnect
from sqlalchemy import select

from backend.app.core.dependency_injection.container import Container, get_container
from backend.app.modules.market_regime.domain.enums import MarketRegime
from backend.app.modules.market_regime.domain.entities import MarketRegimeResult
from backend.app.core.database.models import (
    MarketRegimeRecord,
    RegimeHistoryRecord,
    RegimeConfidenceRecord,
    RegimeEventRecord,
    MarketQualityHistoryRecord,
)

router = APIRouter(prefix="/market-regime", tags=["market-regime"])
ContainerDep = Annotated[Container, Depends(get_container)]


@router.get("/{symbol}/{timeframe}", response_model=MarketRegime)
async def get_market_regime(
    symbol: str,
    timeframe: str,
    container: ContainerDep,
) -> MarketRegime:
    """Analyze and return the current market regime for a symbol and timeframe (legacy endpoint)."""
    try:
        # Keep backwards compatibility using the original detector
        return await container.regime_detector.analyze_regime(symbol, timeframe)
    except Exception as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@router.get("/{symbol}/{timeframe}/current-regime", response_model=MarketRegimeResult)
async def get_current_regime_result(
    symbol: str,
    timeframe: str,
    container: ContainerDep,
) -> MarketRegimeResult:
    """Return the detailed, multi-factor regime result including quality, confidence, and strategy suggestions."""
    try:
        return await container.regime_coordinator.process_classification(symbol, timeframe)
    except Exception as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@router.get("/{symbol}/{timeframe}/regime-history")
async def get_regime_history(
    symbol: str,
    timeframe: str,
    container: ContainerDep,
    limit: int = 50,
) -> List[dict]:
    """Retrieve historical regime transitions."""
    try:
        records = await container.regime_coordinator._regime_repository.get_history(symbol, timeframe, limit)
        return [
            {
                "symbol": r.symbol,
                "timeframe": r.timeframe,
                "old_regime": r.old_regime,
                "new_regime": r.new_regime,
                "confidence": r.confidence,
                "timestamp": r.timestamp.isoformat(),
            }
            for r in records
        ]
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@router.get("/{symbol}/{timeframe}/market-quality")
async def get_market_quality_history(
    symbol: str,
    timeframe: str,
    container: ContainerDep,
    limit: int = 50,
) -> List[dict]:
    """Retrieve historical market quality composite scores."""
    try:
        records = await container.regime_coordinator._regime_repository.get_quality_history(symbol, timeframe, limit)
        return [
            {
                "symbol": r.symbol,
                "timeframe": r.timeframe,
                "score": r.score,
                "grade": r.grade,
                "timestamp": r.timestamp.isoformat(),
            }
            for r in records
        ]
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@router.get("/{symbol}/{timeframe}/current-confidence")
async def get_current_confidence(
    symbol: str,
    timeframe: str,
    container: ContainerDep,
) -> dict:
    """Retrieve the latest calculated regime classification confidence."""
    try:
        record = await container.regime_coordinator._regime_repository.get_latest(symbol, timeframe)
        if not record:
            raise HTTPException(status_code=404, detail="No regime records found")
        return {
            "symbol": symbol.upper(),
            "timeframe": timeframe.upper(),
            "regime": record.regime,
            "confidence": record.confidence if record.confidence is not None else 100.0,
            "timestamp": record.timestamp.isoformat(),
        }
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@router.get("/{symbol}/{timeframe}/regime-events")
async def get_regime_events(
    symbol: str,
    timeframe: str,
    container: ContainerDep,
    limit: int = 50,
) -> List[dict]:
    """Retrieve regime-related event logs."""
    try:
        async with container.database_manager.session() as session:
            result = await session.execute(
                select(RegimeEventRecord)
                .where(
                    RegimeEventRecord.symbol == symbol.upper(),
                    RegimeEventRecord.timeframe == timeframe.upper(),
                )
                .order_by(RegimeEventRecord.timestamp.desc())
                .limit(limit)
            )
            records = result.scalars().all()
            return [
                {
                    "event_type": r.event_type,
                    "payload": r.payload,
                    "timestamp": r.timestamp.isoformat(),
                }
                for r in records
            ]
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@router.get("/health/report")
async def get_health_report(
    container: ContainerDep,
) -> dict:
    """Get regime classification health metrics and latency stats."""
    return container.regime_coordinator._health.get_health_report()


@router.websocket("/ws/{symbol}")
async def regime_ws_endpoint(websocket: WebSocket, symbol: str, container: ContainerDep):
    """WebSocket connection to stream live market regime updates."""
    from fastapi import status as ws_status
    from backend.app.api.v1.websocket import verify_ws_token

    if not verify_ws_token(websocket):
        await websocket.close(code=ws_status.WS_1008_POLICY_VIOLATION)
        return
    await websocket.accept()
    subscriptions = {symbol.upper()}
    try:
        while True:
            # Keep connection alive, listen for any commands
            data_str = await websocket.receive_text()
            try:
                msg = json.loads(data_str)
                action = msg.get("action")
                sub_symbol = msg.get("symbol")
                if action == "subscribe" and sub_symbol:
                    subscriptions.add(sub_symbol.upper())
                    await websocket.send_text(json.dumps({"status": "subscribed", "symbol": sub_symbol.upper()}))
                elif action == "unsubscribe" and sub_symbol:
                    subscriptions.discard(sub_symbol.upper())
                    await websocket.send_text(json.dumps({"status": "unsubscribed", "symbol": sub_symbol.upper()}))
            except Exception:
                await websocket.send_text(json.dumps({"error": "Invalid format. Expected JSON."}))
    except WebSocketDisconnect:
        pass
