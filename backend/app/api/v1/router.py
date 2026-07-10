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
from backend.app.modules.position.api.router import router as position_router
from backend.app.modules.position.websocket.position_ws import router as position_ws_router
from backend.app.modules.analytics.api.router import router as analytics_router
from backend.app.modules.trade_journal.api.router import router as journal_router
from backend.app.modules.paper_trading.api.router import router as paper_router
from backend.app.modules.replay.api.router import router as replay_router
from backend.app.modules.replay.websocket.replay_ws import router as replay_ws_router
from backend.app.modules.mentor_ai.api.router import router as mentor_router
from backend.app.modules.mentor_ai.websocket.mentor_ws import router as mentor_ws_router
from backend.app.modules.settings.api.router import router as settings_router
from backend.app.modules.strategy_engine.api.router import router as strategies_router
from backend.app.modules.notification.api.router import router as notifications_router
from backend.app.modules.notification.websocket.notification_ws import router as notifications_ws_router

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
api_v1_router.include_router(position_router)
api_v1_router.include_router(position_ws_router)
api_v1_router.include_router(analytics_router)
api_v1_router.include_router(journal_router)
api_v1_router.include_router(paper_router)
api_v1_router.include_router(replay_router)
api_v1_router.include_router(replay_ws_router)
api_v1_router.include_router(mentor_router)
api_v1_router.include_router(mentor_ws_router)
api_v1_router.include_router(settings_router)
api_v1_router.include_router(strategies_router)
api_v1_router.include_router(notifications_router)
api_v1_router.include_router(notifications_ws_router)
