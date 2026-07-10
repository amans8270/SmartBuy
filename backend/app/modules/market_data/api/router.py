"""Market data REST router."""

from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query

from backend.app.core.dependency_injection.container import Container, get_container
from backend.app.modules.market_data.api.schemas import LivePriceResponse, MarketStatusResponse
from backend.app.modules.market_data.domain.entities import Candle, OptionChainData

router = APIRouter(prefix="/market", tags=["market"])
ContainerDep = Annotated[Container, Depends(get_container)]


@router.get("/candles/{symbol}/{timeframe}", response_model=Candle)
async def get_latest_candle(
    symbol: str,
    timeframe: str,
    container: ContainerDep,
) -> Candle:
    """Return the latest candle for a symbol and timeframe."""
    candle = await container.market_data_service.get_latest_candle(symbol, timeframe)
    if not candle:
        raise HTTPException(
            status_code=404,
            detail=f"No candle found for {symbol} and timeframe {timeframe}",
        )
    return candle


@router.get("/candles/{symbol}/{timeframe}/history", response_model=list[Candle])
async def get_candle_history(
    symbol: str,
    timeframe: str,
    start: Annotated[
        datetime,
        Query(alias="from", description="Start timestamp (ISO-8601 UTC)"),
    ],
    end: Annotated[
        datetime,
        Query(alias="to", description="End timestamp (ISO-8601 UTC)"),
    ],
    container: ContainerDep,
) -> list[Candle]:
    """Return candle history between from and to timestamps."""
    return await container.candle_repository.get_history(
        symbol=symbol,
        timeframe=timeframe,
        start=start,
        end=end,
    )


@router.get("/option-chain/{symbol}", response_model=OptionChainData)
async def get_option_chain(
    symbol: str,
    container: ContainerDep,
) -> OptionChainData:
    """Return the latest option-chain snapshot."""
    chain = await container.market_data_service.get_option_chain(symbol)
    if not chain:
        raise HTTPException(
            status_code=404,
            detail=f"No option chain found for symbol {symbol}",
        )
    return chain


@router.get("/status", response_model=MarketStatusResponse)
async def get_market_status(
    container: ContainerDep,
) -> MarketStatusResponse:
    """Return current market session status."""
    status = container.market_data_service.get_market_status()
    return MarketStatusResponse(status=status)


@router.get("/live/{symbol}", response_model=LivePriceResponse)
async def get_live_price(
    symbol: str,
    container: ContainerDep,
) -> LivePriceResponse:
    """Return the latest live price for a symbol."""
    try:
        price = await container.market_data_service.get_live_price(symbol)
        return LivePriceResponse(symbol=symbol.upper(), price=price)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
