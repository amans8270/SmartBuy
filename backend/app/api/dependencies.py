"""Shared API dependencies."""

from __future__ import annotations

from typing import Annotated
from uuid import UUID

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import OAuth2PasswordBearer

from backend.app.core.dependency_injection.container import Container, get_container
from backend.app.modules.auth.domain.entities import TokenPayload, User
from backend.app.modules.auth.domain.enums import UserRole
from backend.app.modules.auth.domain.exceptions import AuthenticationError
from backend.app.modules.auth.services.token_service import TokenService

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login", auto_error=True)

ContainerDep = Annotated[Container, Depends(get_container)]


def _decode_access_token(token: str) -> TokenPayload:
    token_service = TokenService()
    try:
        payload = token_service.decode_token(token)
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"},
        )
    if payload.token_type != "access":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token type",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return payload


async def get_current_user_id(token: Annotated[str, Depends(oauth2_scheme)]) -> UUID:
    """Decode JWT and return user ID. Raises 401 if invalid."""
    payload = _decode_access_token(token)
    try:
        return UUID(payload.sub)
    except (ValueError, TypeError):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"},
        )


async def get_token_payload(token: Annotated[str, Depends(oauth2_scheme)]) -> TokenPayload:
    """Return validated access-token claims."""
    return _decode_access_token(token)


async def get_current_user(
    token: Annotated[str, Depends(oauth2_scheme)],
    container: ContainerDep,
) -> User:
    """Load active user from DB (revokes deactivated accounts immediately)."""
    payload = _decode_access_token(token)
    try:
        user_id = UUID(payload.sub)
        return await container.auth_service.get_current_user(user_id)
    except AuthenticationError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=exc.detail,
            headers={"WWW-Authenticate": "Bearer"},
        )
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"},
        )


def require_roles(*roles: UserRole):
    """Dependency factory enforcing RBAC against DB-backed user role."""

    allowed = {r.value if isinstance(r, UserRole) else str(r) for r in roles}

    async def _checker(user: Annotated[User, Depends(get_current_user)]) -> User:
        if user.role.value not in allowed:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Insufficient permissions",
            )
        return user

    return _checker


CurrentUserIdDep = Annotated[UUID, Depends(get_current_user_id)]
CurrentUserDep = Annotated[User, Depends(get_current_user)]
TokenPayloadDep = Annotated[TokenPayload, Depends(get_token_payload)]
TraderUserDep = Annotated[User, Depends(require_roles(UserRole.ADMIN, UserRole.TRADER))]
AdminUserDep = Annotated[User, Depends(require_roles(UserRole.ADMIN))]
