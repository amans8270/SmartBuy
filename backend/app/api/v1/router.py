"""API v1 routing."""

from fastapi import APIRouter

from backend.app.api.v1.system import router as system_router
from backend.app.modules.constitution.api.router import router as constitution_router
from backend.app.modules.market_data.api.router import router as market_router
from backend.app.modules.indicator_engine.api.router import router as indicator_router
from backend.app.modules.market_regime.api.router import router as regime_router
from backend.app.modules.research.api.router import router as research_router
from backend.app.modules.decision.api.router import router as decision_router
from backend.app.modules.ai_governor.api.router import router as ai_router
from backend.app.modules.risk.api.router import router as risk_router
from backend.app.modules.broker.api.router import router as broker_router
from backend.app.modules.execution.api.router import router as execution_router

api_v1_router = APIRouter()
api_v1_router.include_router(system_router)
api_v1_router.include_router(constitution_router)
api_v1_router.include_router(market_router)
api_v1_router.include_router(indicator_router)
api_v1_router.include_router(regime_router)
api_v1_router.include_router(research_router)
api_v1_router.include_router(decision_router)
api_v1_router.include_router(ai_router)
api_v1_router.include_router(risk_router)
api_v1_router.include_router(broker_router)
api_v1_router.include_router(execution_router)
