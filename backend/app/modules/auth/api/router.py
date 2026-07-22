"""Auth API router — registration, login, token refresh, and user info."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.security import OAuth2PasswordRequestForm
from pydantic import BaseModel, Field

from backend.app.api.dependencies import CurrentUserIdDep
from backend.app.api.responses import APIResponse
from backend.app.core.dependency_injection.container import Container, get_container
from backend.app.core.security.rate_limit import enforce_auth_rate_limit
from backend.app.modules.auth.domain.entities import RegisterRequest
from backend.app.modules.auth.domain.exceptions import (
    AuthenticationError,
    UserExistsError,
)

router = APIRouter(prefix="/auth", tags=["Auth"])
ContainerDep = Annotated[Container, Depends(get_container)]


class RefreshTokenRequest(BaseModel):
    refresh_token: str = Field(..., min_length=10)


def _auth_limit(request: Request, container: Container) -> None:
    settings = container.settings
    enforce_auth_rate_limit(
        request,
        limit=settings.auth_rate_limit_requests,
        window_seconds=settings.auth_rate_limit_window_seconds,
    )


@router.post("/register", response_model=APIResponse, status_code=status.HTTP_201_CREATED)
async def register(
    body: RegisterRequest,
    request: Request,
    container: ContainerDep,
) -> APIResponse:
    """Register a new user account (always as trader)."""
    _auth_limit(request, container)
    try:
        result = await container.auth_service.register(body)
        return APIResponse(success=True, data=result.model_dump(mode="json"))
    except UserExistsError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=exc.detail)


@router.post("/login", response_model=APIResponse)
async def login(
    form_data: Annotated[OAuth2PasswordRequestForm, Depends()],
    request: Request,
    container: ContainerDep,
) -> APIResponse:
    """Authenticate and return JWT token pair."""
    _auth_limit(request, container)
    try:
        result = await container.auth_service.login(form_data.username, form_data.password)
        return APIResponse(success=True, data=result.model_dump(mode="json"))
    except AuthenticationError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=exc.detail,
            headers={"WWW-Authenticate": "Bearer"},
        )


@router.post("/refresh", response_model=APIResponse)
async def refresh_token(
    body: RefreshTokenRequest,
    request: Request,
    container: ContainerDep,
) -> APIResponse:
    """Exchange a valid refresh token for a new token pair."""
    _auth_limit(request, container)
    try:
        tokens = await container.auth_service.refresh(body.refresh_token)
        return APIResponse(success=True, data=tokens.model_dump(mode="json"))
    except AuthenticationError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=exc.detail,
            headers={"WWW-Authenticate": "Bearer"},
        )


@router.get("/me", response_model=APIResponse)
async def get_me(
    user_id: CurrentUserIdDep,
    container: ContainerDep,
) -> APIResponse:
    """Return the currently authenticated user's profile."""
    try:
        user = await container.auth_service.get_current_user(user_id)
        return APIResponse(success=True, data=user.model_dump(mode="json"))
    except AuthenticationError as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=exc.detail)
