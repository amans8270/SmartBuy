"""OAuth Authentication service for Upstox."""

from datetime import UTC, datetime, timedelta
import urllib.parse
from typing import Optional
import httpx
import structlog
from backend.app.core.config.settings import Settings
from backend.app.modules.broker.domain.entities import BrokerToken
from backend.app.modules.broker.exceptions import AuthenticationException
from backend.app.modules.broker.repositories.token_repository import TokenRepository
from backend.app.modules.broker.services.token_manager import TokenManager

logger = structlog.get_logger(__name__)


class OAuthService:
    """Manages Upstox OAuth 2.0 lifecycle: auth url, code exchange, and token validity checks."""

    def __init__(
        self,
        settings: Settings,
        token_repository: TokenRepository,
        token_manager: TokenManager,
    ) -> None:
        self._settings = settings
        self._token_repository = token_repository
        self._token_manager = token_manager
        self._client_id = settings.upstox_client_id
        self._client_secret = settings.upstox_client_secret
        self._redirect_uri = settings.upstox_redirect_uri
        self._token_url = f"{settings.upstox_base_url.rstrip('/')}/oauth/token"

    def get_authorization_url(self, state: Optional[str] = None) -> str:
        """Construct the login page redirect URL."""
        base_url = "https://api.upstox.com/v2/login/authorization/dialog"
        params = {
            "client_id": self._client_id,
            "redirect_uri": self._redirect_uri,
            "response_type": "code",
        }
        if state:
            params["state"] = state
        return f"{base_url}?{urllib.parse.urlencode(params)}"

    async def exchange_code_for_token(self, auth_code: str) -> BrokerToken:
        """Exchange the code from the redirect URL callback for a secure Access Token."""
        payload = {
            "code": auth_code,
            "client_id": self._client_id,
            "client_secret": self._client_secret,
            "redirect_uri": self._redirect_uri,
            "grant_type": "authorization_code",
        }
        
        async with httpx.AsyncClient(timeout=10.0) as client:
            try:
                response = await client.post(
                    self._token_url,
                    data=payload,
                    headers={"Content-Type": "application/x-www-form-urlencoded"},
                )
                if response.status_code != 200:
                    raise AuthenticationException(
                        f"Upstox token exchange failed: {response.text}"
                    )
                
                data = response.json()
                access_token = data.get("access_token")
                if not access_token:
                    raise AuthenticationException("Access token missing in token response.")
                
                expires_in = int(data.get("expires_in", 86400))  # Default 24 hours
                expires_at = datetime.now(UTC) + timedelta(seconds=expires_in)
                refresh_token = data.get("refresh_token")
                
                # Encrypt values
                encrypted_access = self._token_manager.encrypt(access_token)
                encrypted_refresh = (
                    self._token_manager.encrypt(refresh_token) if refresh_token else None
                )
                
                token = BrokerToken(
                    client_id=self._client_id,
                    access_token=encrypted_access,
                    refresh_token=encrypted_refresh,
                    expires_at=expires_at,
                )
                
                await self._token_repository.save(token)
                logger.info("Successfully authenticated with Upstox", client_id=self._client_id)
                return token
                
            except Exception as ex:
                if isinstance(ex, AuthenticationException):
                    raise ex
                logger.error("Token exchange network exception", error=str(ex))
                raise AuthenticationException(f"OAuth request error: {str(ex)}") from ex

    async def get_valid_token(self) -> Optional[str]:
        """Fetch and check local token. Decrypts and returns if valid, else returns None."""
        token = await self._token_repository.get(self._client_id)
        if not token:
            return None
        
        # Check buffer expiration (e.g. 5 minutes buffer)
        if datetime.now(UTC) + timedelta(minutes=5) >= token.expires_at.replace(tzinfo=UTC):
            logger.info("Local token is expired or close to expiry.")
            return None
            
        return self._token_manager.decrypt(token.access_token)

    async def logout(self) -> bool:
        """Log out by deleting local tokens."""
        return await self._token_repository.delete(self._client_id)
