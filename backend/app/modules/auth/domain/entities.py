"""Auth domain entities (Pydantic models)."""

from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, Field

from backend.app.modules.auth.domain.enums import UserRole


class User(BaseModel):
    """Domain representation of a user."""

    id: UUID
    username: str
    email: str
    role: UserRole = UserRole.TRADER
    is_active: bool = True
    created_at: datetime
    updated_at: datetime
    last_login_at: Optional[datetime] = None


class TokenPair(BaseModel):
    """Access + refresh JWT pair returned on login/register."""

    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class TokenPayload(BaseModel):
    """Decoded JWT claims."""

    sub: str  # user-id as string
    token_type: str  # "access" | "refresh"
    role: str
    exp: int
    iat: int


class RegisterRequest(BaseModel):
    """Payload for user registration. Role is never client-controlled."""

    username: str = Field(..., min_length=3, max_length=100)
    email: str = Field(..., min_length=5, max_length=255)
    password: str = Field(..., min_length=8, max_length=128)


class LoginResponse(BaseModel):
    """Shape of the successful login/register response data."""

    user: User
    tokens: TokenPair
