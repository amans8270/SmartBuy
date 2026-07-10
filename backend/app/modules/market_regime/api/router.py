"""Market regime REST router."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException

from backend.app.core.dependency_injection.container import Container, get_container
from backend.app.modules.market_regime.domain.enums import MarketRegime

router = APIRouter(prefix="/market-regime", tags=["market-regime"])
ContainerDep = Annotated[Container, Depends(get_container)]


@router.get("/{symbol}/{timeframe}", response_model=MarketRegime)
async def get_market_regime(
    symbol: str,
    timeframe: str,
    container: ContainerDep,
) -> MarketRegime:
    """Analyze and return the current market regime for a symbol and timeframe."""
    try:
        return await container.regime_detector.analyze_regime(symbol, timeframe)
    except Exception as exc:
        raise HTTPException(status_code=404, detail=str(exc))
