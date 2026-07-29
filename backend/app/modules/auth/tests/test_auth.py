"""Comprehensive tests for the JWT authentication module."""

from __future__ import annotations

import time
from datetime import UTC, datetime, timedelta
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import UUID, uuid4

import pytest

from backend.app.core.security.password import hash_password, verify_password
from backend.app.modules.auth.domain.entities import (
    RegisterRequest,
    TokenPair,
    TokenPayload,
    User,
)
from backend.app.modules.auth.domain.enums import UserRole
from backend.app.modules.auth.domain.exceptions import (
    AuthenticationError,
    AuthorizationError,
    UserExistsError,
)
from backend.app.modules.auth.services.token_service import TokenService
from backend.app.modules.auth.services.auth_service import AuthService


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture()
def settings():
    """Create a minimal Settings-like object for token service tests."""
    s = MagicMock()
    s.jwt_secret_key = "test-secret-key-do-not-use-in-prod"
    s.jwt_algorithm = "HS256"
    s.access_token_expire_minutes = 30
    s.refresh_token_expire_days = 7
    return s


@pytest.fixture()
def token_service(settings):
    return TokenService(settings=settings)


@pytest.fixture()
def user_repo():
    repo = AsyncMock()
    return repo


@pytest.fixture()
def auth_service(user_repo, token_service):
    return AuthService(user_repository=user_repo, token_service=token_service)


@pytest.fixture()
def sample_user_record():
    """Return a mock UserRecord that looks like a SQLAlchemy record."""
    now = datetime.now(UTC)
    record = MagicMock()
    record.id = uuid4()
    record.username = "trader1"
    record.email = "trader1@example.com"
    record.hashed_password = hash_password("Str0ng!Pass")
    record.role = "trader"
    record.is_active = True
    record.created_at = now
    record.updated_at = now
    record.last_login_at = None
    return record


# ---------------------------------------------------------------------------
# 1. Password hashing / verification
# ---------------------------------------------------------------------------

class TestPasswordHashing:
    def test_hash_returns_bcrypt_string(self):
        hashed = hash_password("my-password")
        assert hashed.startswith("$2b$") or hashed.startswith("$2a$")

    def test_verify_correct_password(self):
        hashed = hash_password("my-password")
        assert verify_password("my-password", hashed) is True

    def test_verify_wrong_password(self):
        hashed = hash_password("my-password")
        assert verify_password("wrong-password", hashed) is False

    def test_hash_produces_unique_salts(self):
        h1 = hash_password("same-input")
        h2 = hash_password("same-input")
        assert h1 != h2  # different salts


# ---------------------------------------------------------------------------
# 2. JWT token creation and decoding
# ---------------------------------------------------------------------------

class TestTokenService:
    def test_create_access_token(self, token_service):
        uid = str(uuid4())
        token = token_service.create_access_token(uid, "trader")
        assert isinstance(token, str) and len(token) > 20

    def test_decode_access_token(self, token_service):
        uid = str(uuid4())
        token = token_service.create_access_token(uid, "trader")
        payload = token_service.decode_token(token)
        assert payload.sub == uid
        assert payload.token_type == "access"
        assert payload.role == "trader"

    def test_create_refresh_token(self, token_service):
        uid = str(uuid4())
        token = token_service.create_refresh_token(uid, "admin")
        payload = token_service.decode_token(token)
        assert payload.token_type == "refresh"
        assert payload.role == "admin"

    def test_create_token_pair(self, token_service):
        uid = str(uuid4())
        pair = token_service.create_token_pair(uid, "viewer")
        assert isinstance(pair, TokenPair)
        assert pair.token_type == "bearer"

        access_payload = token_service.decode_token(pair.access_token)
        refresh_payload = token_service.decode_token(pair.refresh_token)
        assert access_payload.token_type == "access"
        assert refresh_payload.token_type == "refresh"

    def test_decode_invalid_token_raises(self, token_service):
        from jose import JWTError
        with pytest.raises(JWTError):
            token_service.decode_token("not.a.valid.jwt")

    def test_decode_token_wrong_secret(self, settings):
        svc1 = TokenService(settings=settings)
        token = svc1.create_access_token(str(uuid4()), "trader")

        # Create a second service with a different secret
        settings2 = MagicMock()
        settings2.jwt_secret_key = "completely-different-secret"
        settings2.jwt_algorithm = "HS256"
        settings2.access_token_expire_minutes = 30
        settings2.refresh_token_expire_days = 7
        svc2 = TokenService(settings=settings2)

        from jose import JWTError
        with pytest.raises(JWTError):
            svc2.decode_token(token)


# ---------------------------------------------------------------------------
# 3. Token expiry validation
# ---------------------------------------------------------------------------

class TestTokenExpiry:
    def test_access_token_expiry_is_set(self, token_service):
        uid = str(uuid4())
        token = token_service.create_access_token(uid, "trader")
        payload = token_service.decode_token(token)
        # exp should be ~30 minutes from now
        expected = int((datetime.now(UTC) + timedelta(minutes=30)).timestamp())
        assert abs(payload.exp - expected) < 5  # within 5 seconds

    def test_refresh_token_expiry_is_set(self, token_service):
        uid = str(uuid4())
        token = token_service.create_refresh_token(uid, "trader")
        payload = token_service.decode_token(token)
        expected = int((datetime.now(UTC) + timedelta(days=7)).timestamp())
        assert abs(payload.exp - expected) < 5

    def test_expired_token_raises(self, settings):
        """Manually create an already-expired token and verify decode fails."""
        settings.access_token_expire_minutes = 0  # immediate expiry
        svc = TokenService(settings=settings)
        # We need to create a token that is already expired — set minutes to -1
        from jose import jwt as jose_jwt
        now = datetime.now(UTC)
        claims = {
            "sub": str(uuid4()),
            "token_type": "access",
            "role": "trader",
            "iat": int(now.timestamp()),
            "exp": int((now - timedelta(seconds=10)).timestamp()),
        }
        token = jose_jwt.encode(claims, settings.jwt_secret_key, algorithm="HS256")

        from jose import JWTError
        with pytest.raises(JWTError):
            svc.decode_token(token)


# ---------------------------------------------------------------------------
# 4. Register flow
# ---------------------------------------------------------------------------

class TestRegisterFlow:
    @pytest.mark.asyncio()
    async def test_register_success(self, auth_service, user_repo):
        user_repo.get_by_username.return_value = None
        user_repo.get_by_email.return_value = None

        # create() should return the record it was given
        async def _create(record):
            return record
        user_repo.create.side_effect = _create

        req = RegisterRequest(
            username="newuser",
            email="new@example.com",
            password="Str0ng!Pass",
        )
        result = await auth_service.register(req)
        assert result.user.username == "newuser"
        assert result.tokens.access_token
        assert result.tokens.refresh_token

    @pytest.mark.asyncio()
    async def test_register_duplicate_username(self, auth_service, user_repo, sample_user_record):
        user_repo.get_by_username.return_value = sample_user_record
        req = RegisterRequest(
            username="trader1",
            email="other@example.com",
            password="Str0ng!Pass",
        )
        with pytest.raises(UserExistsError, match="already taken"):
            await auth_service.register(req)

    @pytest.mark.asyncio()
    async def test_register_duplicate_email(self, auth_service, user_repo, sample_user_record):
        user_repo.get_by_username.return_value = None
        user_repo.get_by_email.return_value = sample_user_record
        req = RegisterRequest(
            username="newuser",
            email="trader1@example.com",
            password="Str0ng!Pass",
        )
        with pytest.raises(UserExistsError, match="already registered"):
            await auth_service.register(req)


# ---------------------------------------------------------------------------
# 5. Login flow
# ---------------------------------------------------------------------------

class TestLoginFlow:
    @pytest.mark.asyncio()
    async def test_login_success(self, auth_service, user_repo, sample_user_record):
        user_repo.get_by_username.return_value = sample_user_record
        user_repo.update_last_login.return_value = None

        result = await auth_service.login("trader1", "Str0ng!Pass")
        assert result.user.username == "trader1"
        assert result.tokens.access_token
        user_repo.update_last_login.assert_awaited_once()

    @pytest.mark.asyncio()
    async def test_login_wrong_password(self, auth_service, user_repo, sample_user_record):
        user_repo.get_by_username.return_value = sample_user_record
        with pytest.raises(AuthenticationError, match="Invalid username or password"):
            await auth_service.login("trader1", "WrongPassword!")

    @pytest.mark.asyncio()
    async def test_login_nonexistent_user(self, auth_service, user_repo):
        user_repo.get_by_username.return_value = None
        with pytest.raises(AuthenticationError, match="Invalid username or password"):
            await auth_service.login("ghost", "any-password")

    @pytest.mark.asyncio()
    async def test_login_inactive_user(self, auth_service, user_repo, sample_user_record):
        sample_user_record.is_active = False
        user_repo.get_by_username.return_value = sample_user_record
        user_repo.get_by_email.return_value = None
        with pytest.raises(AuthenticationError, match="deactivated"):
            await auth_service.login("trader1", "Str0ng!Pass")


class TestAdminLoginFlow:
    @pytest.mark.asyncio()
    async def test_admin_login_auto_provisions_and_returns_admin_jwt(self, user_repo, token_service):
        from backend.app.core.config.settings import Settings
        from backend.app.modules.auth.services.auth_service import AuthService
        from backend.app.modules.auth.domain.enums import UserRole

        settings = Settings(
            admin_email="admin@smartbuy.ai",
            admin_password="AdminSecretPassword123!",
            admin_username="admin",
        )
        svc = AuthService(user_repository=user_repo, token_service=token_service, settings=settings)

        user_repo.get_by_email.return_value = None
        user_repo.get_by_username.return_value = None

        async def _create(record):
            return record
        user_repo.create.side_effect = _create

        # Login with admin email
        result = await svc.login("admin@smartbuy.ai", "AdminSecretPassword123!")
        assert result.user.role == UserRole.ADMIN
        assert result.user.email == "admin@smartbuy.ai"
        assert result.tokens.access_token

        # Decode token and verify admin role in claims
        claims = token_service.decode_token(result.tokens.access_token)
        assert claims.role == "admin"


# ---------------------------------------------------------------------------
# 6. Refresh flow
# ---------------------------------------------------------------------------

class TestRefreshFlow:
    @pytest.mark.asyncio()
    async def test_refresh_success(self, auth_service, user_repo, token_service, sample_user_record):
        user_repo.get_by_id.return_value = sample_user_record
        refresh = token_service.create_refresh_token(str(sample_user_record.id), "trader")
        tokens = await auth_service.refresh(refresh)
        assert isinstance(tokens, TokenPair)
        assert tokens.access_token
        assert tokens.refresh_token

    @pytest.mark.asyncio()
    async def test_refresh_with_access_token_fails(self, auth_service, token_service, sample_user_record):
        access = token_service.create_access_token(str(sample_user_record.id), "trader")
        with pytest.raises(AuthenticationError, match="not a refresh token"):
            await auth_service.refresh(access)

    @pytest.mark.asyncio()
    async def test_refresh_invalid_token(self, auth_service):
        with pytest.raises(AuthenticationError, match="Invalid or expired"):
            await auth_service.refresh("garbage-token")


# ---------------------------------------------------------------------------
# 7. Get current user
# ---------------------------------------------------------------------------

class TestGetCurrentUser:
    @pytest.mark.asyncio()
    async def test_get_current_user_success(self, auth_service, user_repo, sample_user_record):
        user_repo.get_by_id.return_value = sample_user_record
        user = await auth_service.get_current_user(sample_user_record.id)
        assert user.username == "trader1"

    @pytest.mark.asyncio()
    async def test_get_current_user_not_found(self, auth_service, user_repo):
        user_repo.get_by_id.return_value = None
        with pytest.raises(AuthenticationError):
            await auth_service.get_current_user(uuid4())


# ---------------------------------------------------------------------------
# 8. Domain entities & enums
# ---------------------------------------------------------------------------

class TestDomainEntities:
    def test_user_role_values(self):
        assert UserRole.ADMIN == "admin"
        assert UserRole.TRADER == "trader"
        assert UserRole.VIEWER == "viewer"

    def test_token_payload_model(self):
        payload = TokenPayload(
            sub=str(uuid4()),
            token_type="access",
            role="trader",
            exp=int(time.time()) + 3600,
            iat=int(time.time()),
        )
        assert UUID(payload.sub)

    def test_exceptions_carry_detail(self):
        e1 = AuthenticationError("bad creds")
        assert e1.detail == "bad creds"
        e2 = AuthorizationError("no role")
        assert e2.detail == "no role"
        e3 = UserExistsError("duplicate")
        assert e3.detail == "duplicate"
