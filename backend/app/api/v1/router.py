"""API v1 routing."""

from fastapi import APIRouter

from backend.app.api.v1.system import router as system_router
from backend.app.modules.constitution.api.router import router as constitution_router
from backend.app.modules.market_data.api.router import router as market_router
from backend.app.modules.indicator_engine.api.router import router as indicator_router
from backend.app.modules.market_regime.api.router import router as regime_router

api_v1_router = APIRouter()
api_v1_router.include_router(system_router)
api_v1_router.include_router(constitution_router)
api_v1_router.include_router(market_router)
api_v1_router.include_router(indicator_router)
api_v1_router.include_router(regime_router)
