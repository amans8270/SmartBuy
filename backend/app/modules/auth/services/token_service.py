"""JWT token creation and verification service."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import structlog
from jose import JWTError, jwt

from backend.app.core.config.settings import Settings, get_settings
from backend.app.modules.auth.domain.entities import TokenPair, TokenPayload

logger = structlog.get_logger(__name__)


class TokenService:
    """Stateless service for JWT creation and verification."""

    def __init__(self, settings: Settings | None = None) -> None:
        self._settings = settings or get_settings()

    def create_access_token(self, user_id: str, role: str) -> str:
        """Create a short-lived access token."""
        now = datetime.now(UTC)
        expire = now + timedelta(minutes=self._settings.access_token_expire_minutes)
        claims = {
            "sub": user_id,
            "token_type": "access",
            "role": role,
            "iat": int(now.timestamp()),
            "exp": int(expire.timestamp()),
        }
        return jwt.encode(claims, self._settings.jwt_secret_key, algorithm=self._settings.jwt_algorithm)

    def create_refresh_token(self, user_id: str, role: str) -> str:
        """Create a long-lived refresh token."""
        now = datetime.now(UTC)
        expire = now + timedelta(days=self._settings.refresh_token_expire_days)
        claims = {
            "sub": user_id,
            "token_type": "refresh",
            "role": role,
            "iat": int(now.timestamp()),
            "exp": int(expire.timestamp()),
        }
        return jwt.encode(claims, self._settings.jwt_secret_key, algorithm=self._settings.jwt_algorithm)

    def create_token_pair(self, user_id: str, role: str) -> TokenPair:
        """Create a matched access + refresh token pair."""
        return TokenPair(
            access_token=self.create_access_token(user_id, role),
            refresh_token=self.create_refresh_token(user_id, role),
        )

    def decode_token(self, token: str) -> TokenPayload:
        """Decode and validate a JWT, returning the structured payload.

        Raises ``JWTError`` if the token is invalid or expired.
        """
        try:
            payload = jwt.decode(
                token,
                self._settings.jwt_secret_key,
                algorithms=[self._settings.jwt_algorithm],
                options={"require": ["exp", "iat", "sub", "token_type"]},
            )
            return TokenPayload(**payload)
        except JWTError:
            logger.warning("jwt_decode_failed", exc_info=True)
            raise
