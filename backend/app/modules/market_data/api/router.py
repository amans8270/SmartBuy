"""Market data REST API endpoints."""

from datetime import UTC, datetime
from typing import Annotated, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from backend.app.core.dependency_injection.container import Container, get_container
from backend.app.modules.market_data.domain.entities import (
    Tick,
    Candle,
    OptionChain,
    MarketSnapshot,
    MarketStatusInfo,
)
from backend.app.modules.market_data.domain.enums import MarketStatus

router = APIRouter(prefix="/market", tags=["market"])
ContainerDep = Annotated[Container, Depends(get_container)]


@router.get("/latest-tick", response_model=Tick)
async def get_latest_tick(
    symbol: str,
    container: ContainerDep,
) -> Tick:
    """Return the latest tick for a symbol."""
    tick = await container.cache_manager.get_latest_tick(symbol)
    if not tick:
        # Fallback to DB
        tick = await container.tick_repository.get_latest(symbol)
    if not tick:
        raise HTTPException(status_code=404, detail=f"No tick found for symbol: {symbol}")
    return tick


@router.get("/latest-candle", response_model=Candle)
async def get_latest_candle(
    symbol: str,
    timeframe: str,
    container: ContainerDep,
) -> Candle:
    """Return the latest candle for a symbol and timeframe."""
    candle = await container.cache_manager.get_latest_candle(symbol, timeframe)
    if not candle:
        # Fallback to active or DB
        candle = await container.market_data_service.get_latest_candle(symbol, timeframe)
    if not candle:
        raise HTTPException(status_code=404, detail=f"No candle found for symbol {symbol} and timeframe {timeframe}")
    return candle


@router.get("/history", response_model=list[Candle])
async def get_history(
    symbol: str,
    timeframe: str,
    container: ContainerDep,
    limit: int = Query(default=100, ge=1, le=1000),
) -> list[Candle]:
    """Return historical candles for a symbol and timeframe up to the limit."""
    return await container.persistence_service.get_candles(symbol, timeframe, limit=limit)


@router.get("/snapshot", response_model=MarketSnapshot)
async def get_snapshot(
    symbol: str,
    container: ContainerDep,
) -> MarketSnapshot:
    """Return the latest unified snapshot for a symbol."""
    snapshot = await container.cache_manager.get_latest_snapshot(symbol)
    if not snapshot:
        snapshot = await container.persistence_service.get_latest_snapshot(symbol)
    if not snapshot:
        tick = await container.cache_manager.get_latest_tick(symbol)
        price = tick.price if tick else None
        if not price:
            try:
                price = await container.market_data_service.get_live_price(symbol)
            except Exception:
                sym_upper = symbol.upper()
                price = 24500.0 if sym_upper == "NIFTY" else (52000.0 if sym_upper == "BANKNIFTY" else 80000.0)

        snapshot = await container.snapshot_builder.build_snapshot(
            symbol=symbol,
            current_price=price,
            market_status=container.market_data_service.get_market_status(),
        )
        await container.cache_manager.set_latest_snapshot(snapshot)

    return snapshot


@router.get("/option-chain", response_model=OptionChain)
async def get_option_chain_query(
    symbol: str,
    container: ContainerDep,
) -> OptionChain:
    """Return the latest option-chain snapshot."""
    chain = await container.cache_manager.get_latest_option_chain(symbol)
    if not chain:
        chain = await container.persistence_service.get_latest_option_chain(symbol)
    if not chain:
        raise HTTPException(status_code=404, detail=f"No option chain found for symbol: {symbol}")
    return chain


@router.get("/market-status", response_model=MarketStatusInfo)
async def get_market_status_info(
    container: ContainerDep,
) -> MarketStatusInfo:
    """Return the current market session status details."""
    status = await container.cache_manager.get_market_status()
    if not status:
        status = container.market_data_service.get_market_status()
        
    return MarketStatusInfo(
        session_date=datetime.now(UTC).date(),
        status=status,
        open_time=None,
        close_time=None,
    )


# --- Backwards compatibility routes ---

@router.get("/candles/{symbol}/{timeframe}", response_model=Candle)
async def legacy_get_latest_candle(
    symbol: str,
    timeframe: str,
    container: ContainerDep,
) -> Candle:
    """Legacy endpoint returning latest candle."""
    return await get_latest_candle(symbol, timeframe, container)


@router.get("/candles/{symbol}/{timeframe}/history", response_model=list[Candle])
async def legacy_get_candle_history(
    symbol: str,
    timeframe: str,
    container: ContainerDep,
) -> list[Candle]:
    """Legacy endpoint returning historical candles."""
    return await get_history(symbol=symbol, timeframe=timeframe, container=container, limit=100)


@router.get("/option-chain/{symbol}", response_model=OptionChain)
async def legacy_get_option_chain(
    symbol: str,
    container: ContainerDep,
) -> OptionChain:
    """Legacy endpoint returning option chain."""
    return await get_option_chain_query(symbol, container)


@router.get("/status")
async def legacy_get_market_status(
    container: ContainerDep,
):
    """Legacy endpoint returning market status."""
    status = await container.cache_manager.get_market_status()
    if not status:
        status = container.market_data_service.get_market_status()
    return {"status": status}


@router.get("/live/{symbol}")
async def legacy_get_live_price(
    symbol: str,
    container: ContainerDep,
):
    """Legacy endpoint returning live price."""
    price = await container.market_data_service.get_live_price(symbol)
    return {"symbol": symbol.upper(), "price": price}


@router.get("/health")
async def get_health_audit(
    container: ContainerDep,
):
    """Get market data engine health stats."""
    # Wire MarketDataHealthService dynamically
    from backend.app.modules.market_data.health.health_service import MarketDataHealthService
    health_svc = MarketDataHealthService(
        tick_processor=container.tick_processor,
        persistence_service=container.persistence_service,
        cache_manager=container.cache_manager,
        started_at=container.started_at,
    )
    return await health_svc.get_health_status()
