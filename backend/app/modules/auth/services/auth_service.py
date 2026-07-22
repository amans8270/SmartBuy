"""Authentication service — register, login, refresh, get_current_user."""

from __future__ import annotations

from datetime import UTC, datetime
from uuid import UUID, uuid4

import structlog

from backend.app.core.database.models import UserRecord
from backend.app.core.security.password import hash_password, verify_password
from backend.app.modules.auth.domain.entities import (
    LoginResponse,
    RegisterRequest,
    TokenPair,
    User,
)
from backend.app.modules.auth.domain.enums import UserRole
from backend.app.modules.auth.domain.exceptions import (
    AuthenticationError,
    UserExistsError,
)
from backend.app.modules.auth.repositories.user_repository import UserRepository
from backend.app.modules.auth.services.token_service import TokenService

logger = structlog.get_logger(__name__)


def _user_from_record(record: UserRecord) -> User:
    """Map a SQLAlchemy UserRecord to a domain User entity."""
    return User(
        id=record.id,
        username=record.username,
        email=record.email,
        role=UserRole(record.role),
        is_active=record.is_active,
        created_at=record.created_at,
        updated_at=record.updated_at,
        last_login_at=record.last_login_at,
    )


class AuthService:
    """High-level authentication workflows."""

    def __init__(
        self,
        user_repository: UserRepository,
        token_service: TokenService,
    ) -> None:
        self._user_repo = user_repository
        self._token_service = token_service

    async def register(self, request: RegisterRequest) -> LoginResponse:
        """Create a new user account and return tokens.

        Raises ``UserExistsError`` if username or email is already taken.
        """
        if await self._user_repo.get_by_username(request.username):
            raise UserExistsError(f"Username '{request.username}' is already taken")
        if await self._user_repo.get_by_email(request.email):
            raise UserExistsError(f"Email '{request.email}' is already registered")

        now = datetime.now(UTC)
        record = UserRecord(
            id=uuid4(),
            username=request.username,
            email=request.email.lower().strip(),
            hashed_password=hash_password(request.password),
            role=UserRole.TRADER.value,  # never accept client-supplied roles
            is_active=True,
            created_at=now,
            updated_at=now,
        )
        record = await self._user_repo.create(record)
        user = _user_from_record(record)
        tokens = self._token_service.create_token_pair(str(user.id), user.role.value)
        logger.info("user_registered", user_id=str(user.id), username=user.username)
        return LoginResponse(user=user, tokens=tokens)

    async def login(self, username: str, password: str) -> LoginResponse:
        """Authenticate a user and return tokens.

        Raises ``AuthenticationError`` on bad credentials or inactive account.
        """
        record = await self._user_repo.get_by_username(username)
        if record is None or not verify_password(password, record.hashed_password):
            raise AuthenticationError("Invalid username or password")
        if not record.is_active:
            raise AuthenticationError("Account is deactivated")

        await self._user_repo.update_last_login(record.id)
        user = _user_from_record(record)
        tokens = self._token_service.create_token_pair(str(user.id), user.role.value)
        logger.info("user_logged_in", user_id=str(user.id), username=user.username)
        return LoginResponse(user=user, tokens=tokens)

    async def refresh(self, refresh_token: str) -> TokenPair:
        """Issue a new token pair given a valid refresh token.

        Raises ``AuthenticationError`` if the refresh token is invalid.
        """
        try:
            payload = self._token_service.decode_token(refresh_token)
        except Exception:
            raise AuthenticationError("Invalid or expired refresh token")

        if payload.token_type != "refresh":
            raise AuthenticationError("Token is not a refresh token")

        record = await self._user_repo.get_by_id(UUID(payload.sub))
        if record is None or not record.is_active:
            raise AuthenticationError("User not found or deactivated")

        # Role must come from DB so demotions/revocations take effect on refresh
        tokens = self._token_service.create_token_pair(payload.sub, record.role)
        logger.info("token_refreshed", user_id=payload.sub)
        return tokens

    async def get_current_user(self, user_id: UUID) -> User:
        """Resolve a user entity from a user ID (extracted from the JWT).

        Raises ``AuthenticationError`` if the user does not exist.
        """
        record = await self._user_repo.get_by_id(user_id)
        if record is None or not record.is_active:
            raise AuthenticationError("User not found or deactivated")
        return _user_from_record(record)
