"""Market data REST API schemas."""

from pydantic import BaseModel, ConfigDict

from backend.app.modules.market_data.domain.enums import MarketStatus


class MarketStatusResponse(BaseModel):
    """Current market session status."""

    model_config = ConfigDict(frozen=True)

    status: MarketStatus


class LivePriceResponse(BaseModel):
    """Latest live price for an instrument."""

    model_config = ConfigDict(frozen=True)

    symbol: str
    price: float
