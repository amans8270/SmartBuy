"""API v1 routing."""

from fastapi import APIRouter

from backend.app.api.v1.system import router as system_router

api_v1_router = APIRouter()
api_v1_router.include_router(system_router)
