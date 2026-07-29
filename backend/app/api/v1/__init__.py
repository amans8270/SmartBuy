"""Version 1 API routing assembly."""

from fastapi import APIRouter, Depends

from backend.app.api.dependencies import get_current_user
from backend.app.api.v1 import system, workflow
from backend.app.modules.approval.api.router import router as approval_router
from backend.app.modules.ai_governor.api.router import router as ai_router
from backend.app.modules.analytics.api.router import router as analytics_router
from backend.app.modules.auth.api.router import router as auth_router
from backend.app.modules.broker.api.router import router as broker_router
from backend.app.modules.broker.api.oauth_public import router as broker_oauth_public_router
from backend.app.modules.constitution.api.router import router as constitution_router
from backend.app.modules.decision.api.router import router as decision_router
from backend.app.modules.execution.api.router import router as execution_router
from backend.app.modules.indicator_engine.api.router import router as indicator_router
from backend.app.modules.market_data.api.router import router as market_router
from backend.app.modules.market_regime.api.router import router as regime_router
from backend.app.modules.mentor_ai.api.router import router as mentor_router
from backend.app.modules.notification.api.router import router as notifications_router
from backend.app.modules.paper_trading.api.router import router as paper_router
from backend.app.modules.position.api.router import router as position_router
from backend.app.modules.replay.api.router import router as replay_router
from backend.app.modules.research.api.router import router as research_router
from backend.app.modules.risk.api.router import router as risk_router
from backend.app.modules.settings.api.router import router as settings_router
from backend.app.modules.strategy_engine.api.router import router as strategies_router
from backend.app.modules.trade_journal.api.router import router as journal_router
from backend.app.modules.trade_review.api.router import router as trade_review_router
from backend.app.modules.trade_opportunity.api.router import router as opportunity_router
from backend.app.modules.debate_engine.api.router import router as debate_router

# Public routers — no JWT (auth + Upstox OAuth browser callback)
auth_api_router = APIRouter()
auth_api_router.include_router(auth_router, tags=["Auth"])
auth_api_router.include_router(broker_oauth_public_router, tags=["Broker OAuth"])

# Protected router — every route below requires a valid JWT + active user.
api_router = APIRouter(dependencies=[Depends(get_current_user)])

# System & Core
api_router.include_router(system.router, tags=["System"])
api_router.include_router(approval_router, tags=["Approval"])
api_router.include_router(trade_review_router, tags=["Trade Review"])
api_router.include_router(workflow.router, prefix="/workflow", tags=["Workflow"])

# Modules
api_router.include_router(market_router, tags=["Market Data"])
api_router.include_router(indicator_router, tags=["Indicators"])
api_router.include_router(regime_router, tags=["Market Regime"])
api_router.include_router(strategies_router, tags=["Strategies"])
api_router.include_router(opportunity_router, tags=["Trade Opportunity"])
api_router.include_router(research_router, tags=["Research"])
api_router.include_router(debate_router, tags=["Debate"])
api_router.include_router(decision_router, tags=["Decision"])
api_router.include_router(risk_router, tags=["Risk"])
api_router.include_router(constitution_router, tags=["Constitution"])
api_router.include_router(execution_router, tags=["Execution"])
api_router.include_router(position_router, tags=["Position"])
api_router.include_router(broker_router, tags=["Broker"])
api_router.include_router(paper_router, tags=["Paper Trading"])
api_router.include_router(journal_router, tags=["Journal"])
api_router.include_router(replay_router, tags=["Replay"])
api_router.include_router(mentor_router, tags=["Mentor AI"])
api_router.include_router(notifications_router, tags=["Notifications"])
api_router.include_router(settings_router, tags=["Settings"])
api_router.include_router(ai_router, tags=["AI Governor"])
api_router.include_router(analytics_router, tags=["Analytics"])
