"""REST endpoints and WebSocket router for the Indicator Engine."""

import json
from typing import Annotated
from fastapi import APIRouter, Depends, HTTPException, WebSocket, WebSocketDisconnect
from sqlalchemy import select

from backend.app.core.dependency_injection.container import Container, get_container
from backend.app.modules.indicator_engine.domain.entities import (
    IndicatorSet,
    IndicatorValue,
    GreeksData,
    MarketQuality,
)
from backend.app.core.database.models import (
    IndicatorValueRecord,
    GreeksRecord,
    MarketQualityRecord,
)

router = APIRouter(prefix="/indicators", tags=["indicators"])
ContainerDep = Annotated[Container, Depends(get_container)]


@router.get("/{symbol}/{timeframe}", response_model=IndicatorSet)
async def get_indicators_for_symbol(
    symbol: str,
    timeframe: str,
    container: ContainerDep,
) -> IndicatorSet:
    """Return all calculated indicators for a symbol/timeframe (path-param style).

    Example: GET /indicators/NIFTY/1M
    """
    try:
        return await container.indicator_engine_service.calculate_all(symbol, timeframe)
    except Exception as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@router.get("/{symbol}/{timeframe}/{indicator_name}", response_model=IndicatorValue)
async def get_single_indicator(
    symbol: str,
    timeframe: str,
    indicator_name: str,
    container: ContainerDep,
) -> IndicatorValue:
    """Return a single indicator value for a symbol/timeframe.

    Example: GET /indicators/NIFTY/1M/RSI
    """
    try:
        indicator_set = await container.indicator_engine_service.calculate_all(symbol, timeframe)
        name_upper = indicator_name.upper()
        value = indicator_set.indicators.get(name_upper)
        if value is None:
            raise HTTPException(
                status_code=404,
                detail=f"Indicator '{indicator_name}' not found for {symbol}/{timeframe}",
            )
        return value
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@router.get("/latest-indicators", response_model=IndicatorSet)
async def get_latest_indicators(
    symbol: str,
    timeframe: str,
    container: ContainerDep,
) -> IndicatorSet:
    """Return the latest technical indicators calculated for the symbol and timeframe."""
    try:
        return await container.indicator_engine_service.calculate_all(symbol, timeframe)
    except Exception as exc:
        raise HTTPException(status_code=404, detail=str(exc))




@router.get("/history", response_model=list[IndicatorValue])
async def get_history(
    symbol: str,
    timeframe: str,
    indicator: str,
    container: ContainerDep,
    limit: int = 100,
) -> list[IndicatorValue]:
    """Retrieve historical calculated indicator values from the database."""
    try:
        async with container.database_manager.session() as session:
            stmt = (
                select(IndicatorValueRecord)
                .where(
                    IndicatorValueRecord.symbol == symbol.upper(),
                    IndicatorValueRecord.timeframe == timeframe.upper(),
                    IndicatorValueRecord.indicator_name == indicator,
                )
                .order_by(IndicatorValueRecord.timestamp.desc())
                .limit(limit)
            )
            result = await session.execute(stmt)
            records = result.scalars().all()
            
            return [
                IndicatorValue(
                    name=r.indicator_name,
                    value=r.value,
                    timestamp=r.timestamp,
                    symbol=r.symbol,
                    timeframe=r.timeframe,
                    metadata=r.metadata_,
                )
                for r in records
            ]
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@router.get("/latest-greeks", response_model=list[GreeksData])
async def get_latest_greeks(
    symbol: str,
    container: ContainerDep,
) -> list[GreeksData]:
    """Return the latest option Greeks calculated for the underlying symbol."""
    try:
        key = f"indicator:{symbol.upper()}:DAILY:Greeks"
        cached = await container.indicator_engine_service.cache_manager.get(key)
        if cached:
            parsed = json.loads(cached)
            return [GreeksData.model_validate(g) for g in parsed]

        # Fallback to database
        async with container.database_manager.session() as session:
            stmt = (
                select(GreeksRecord)
                .where(GreeksRecord.symbol == symbol.upper())
                .order_by(GreeksRecord.timestamp.desc())
                .limit(100)  # Fetch recent strikes
            )
            res = await session.execute(stmt)
            records = res.scalars().all()
            if not records:
                raise HTTPException(status_code=404, detail="No option Greeks found.")
                
            return [
                GreeksData(
                    symbol=r.symbol,
                    strike_price=r.strike_price,
                    option_type=r.option_type,
                    timestamp=r.timestamp,
                    delta=r.delta,
                    gamma=r.gamma,
                    theta=r.theta,
                    vega=r.vega,
                    rho=r.rho,
                )
                for r in records
            ]
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@router.get("/latest-market-quality", response_model=MarketQuality)
async def get_latest_market_quality(
    symbol: str,
    timeframe: str,
    container: ContainerDep,
) -> MarketQuality:
    """Return the latest composite market quality score for the symbol and timeframe."""
    try:
        key = f"indicator:{symbol.upper()}:{timeframe.upper()}:MarketQuality"
        cached = await container.indicator_engine_service.cache_manager.get(key)
        if cached:
            return MarketQuality.model_validate_json(cached)

        # Fallback to database
        async with container.database_manager.session() as session:
            stmt = (
                select(MarketQualityRecord)
                .where(
                    MarketQualityRecord.symbol == symbol.upper(),
                    MarketQualityRecord.timeframe == timeframe.upper(),
                )
                .order_by(MarketQualityRecord.timestamp.desc())
                .limit(1)
            )
            res = await session.execute(stmt)
            r = res.scalars().first()
            if not r:
                raise HTTPException(status_code=404, detail="No market quality data found.")
                
            return MarketQuality(
                symbol=r.symbol,
                timeframe=r.timeframe,
                timestamp=r.timestamp,
                trend_strength=r.trend_strength,
                momentum_strength=r.momentum_strength,
                volatility_score=r.volatility_score,
                liquidity_score=r.liquidity_score,
                participation_score=r.participation_score,
                market_quality_score=r.market_quality_score,
            )
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@router.get("/indicator-status")
async def get_indicator_status(
    container: ContainerDep,
) -> dict:
    """Return the health metrics and performance stats of the Indicator Engine."""
    return container.indicator_engine_service.health_service.get_health_report()


@router.websocket("/ws")
async def indicator_ws_endpoint(websocket: WebSocket, container: ContainerDep):
    """WebSocket server for subscribing to real-time indicator broadcasts."""
    from fastapi import status as ws_status
    from backend.app.api.v1.websocket import verify_ws_token

    if not verify_ws_token(websocket):
        await websocket.close(code=ws_status.WS_1008_POLICY_VIOLATION)
        return
    await websocket.accept()
    subscriptions = set()
    try:
        while True:
            # Receive client subscription commands (e.g. {"action": "subscribe", "symbol": "NIFTY"})
            data_str = await websocket.receive_text()
            try:
                msg = json.loads(data_str)
                action = msg.get("action")
                symbol = msg.get("symbol")
                if action == "subscribe" and symbol:
                    subscriptions.add(symbol.upper())
                    await websocket.send_text(json.dumps({"status": "subscribed", "symbol": symbol.upper()}))
                elif action == "unsubscribe" and symbol:
                    subscriptions.discard(symbol.upper())
                    await websocket.send_text(json.dumps({"status": "unsubscribed", "symbol": symbol.upper()}))
            except Exception:
                await websocket.send_text(json.dumps({"error": "Invalid format. Expected JSON."}))
    except WebSocketDisconnect:
        pass
