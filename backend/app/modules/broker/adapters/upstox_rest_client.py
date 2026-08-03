"""Upstox REST API Client adapter."""

import asyncio
import logging
from typing import Any, Mapping, Optional
import httpx
import structlog
from backend.app.core.config.settings import Settings
from backend.app.modules.broker.exceptions import (
    AuthenticationException,
    ConnectionException,
    NetworkException,
    RateLimitException,
    TokenExpiredException,
)
from backend.app.modules.broker.repositories.token_repository import TokenRepository
from backend.app.modules.broker.services.token_manager import TokenManager

logger = structlog.get_logger(__name__)


class UpstoxRestClient:
    """Async HTTP wrapper client for the Upstox REST API."""

    def __init__(
        self,
        settings: Settings,
        token_repository: TokenRepository,
        token_manager: TokenManager,
    ) -> None:
        self._settings = settings
        self._token_repository = token_repository
        self._token_manager = token_manager
        self._base_url = settings.upstox_base_url.rstrip("/")
        self._client_id = settings.upstox_client_id
        self._client = httpx.AsyncClient(timeout=10.0)

    async def close(self) -> None:
        """Close connection client."""
        await self._client.aclose()

    async def _get_access_token(self) -> Optional[str]:
        """Retrieve the active trading access token (OAuth short-lived, renewed daily)."""
        token = await self._token_repository.get(self._client_id)
        if token:
            return self._token_manager.decrypt(token.access_token)
        if self._settings.upstox_access_token:
            return self._settings.upstox_access_token
        return None

    def _get_analytics_token(self) -> Optional[str]:
        """Return the long-lived analytics token (1-year validity, read-only market data)."""
        return self._settings.upstox_analytics_token or None

    async def analytics_request(
        self,
        method: str,
        path: str,
        params: Optional[Mapping[str, Any]] = None,
        json: Optional[Any] = None,
        headers: Optional[dict[str, str]] = None,
        max_retries: int = 3,
        backoff_factor: float = 1.5,
    ) -> Any:
        """Execute requests using the long-lived Analytics Token (read-only market data / streaming).

        Falls back to the regular access token if no analytics token is configured.
        """
        token = self._get_analytics_token()
        if not token:
            # Graceful fallback: try the short-lived OAuth token instead
            token = await self._get_access_token()
        if not token:
            raise AuthenticationException(
                "No analytics or access token configured. "
                "Set SMARTBUY_UPSTOX_ANALYTICS_TOKEN or complete OAuth login."
            )
        extra_headers = dict(headers or {})
        extra_headers["Authorization"] = f"Bearer {token}"
        extra_headers["Accept"] = "application/json"
        return await self.request(
            method=method,
            path=path,
            params=params,
            json=json,
            headers=extra_headers,
            requires_auth=False,  # auth header already injected above
            max_retries=max_retries,
            backoff_factor=backoff_factor,
        )

    async def request(
        self,
        method: str,
        path: str,
        params: Optional[Mapping[str, Any]] = None,
        json: Optional[Any] = None,
        headers: Optional[dict[str, str]] = None,
        requires_auth: bool = True,
        max_retries: int = 3,
        backoff_factor: float = 1.5,
    ) -> Any:
        clean_path = path.lstrip("/")
        if clean_path.startswith("http://") or clean_path.startswith("https://"):
            url = clean_path
        elif clean_path.startswith("v3/") or clean_path.startswith("v1/"):
            base_root = self._base_url.split("/v")[0]
            url = f"{base_root}/{clean_path}"
        else:
            url = f"{self._base_url}/{clean_path}"
        req_headers = dict(headers or {})

        if requires_auth:
            token = await self._get_access_token()
            if not token:
                raise AuthenticationException("No active token session found. Please log in.")
            req_headers["Authorization"] = f"Bearer {token}"
            req_headers["Accept"] = "application/json"


        last_ex: Optional[Exception] = None
        for attempt in range(1, max_retries + 1):
            try:
                logger.debug("Upstox HTTP Request", method=method, url=url, attempt=attempt)
                response = await self._client.request(
                    method=method,
                    url=url,
                    params=params,
                    json=json,
                    headers=req_headers,
                )
                
                # Check rate limits
                if response.status_code == 429:
                    raise RateLimitException("Upstox REST API rate limit exceeded.")

                # Check token expiration
                if response.status_code == 401:
                    raise TokenExpiredException("Upstox access token expired or invalid.")

                # Handle specific error status codes
                response.raise_for_status()
                
                # Parse and return payload
                return response.json()

            except httpx.HTTPStatusError as ex:
                last_ex = ex
                logger.error(
                    "Upstox HTTP Status Error",
                    status_code=ex.response.status_code,
                    response=ex.response.text,
                    url=url,
                )
                if ex.response.status_code in (400, 403, 404):
                    raise ConnectionException(
                        f"Upstox REST returned error: {ex.response.text}",
                        details={"status_code": ex.response.status_code},
                    ) from ex
                if ex.response.status_code == 401:
                    raise TokenExpiredException("Session token unauthorized.") from ex
                if ex.response.status_code == 429:
                    raise RateLimitException("API Rate Limited.") from ex

            except (httpx.NetworkError, httpx.TimeoutException) as ex:
                last_ex = ex
                logger.warn(
                    "Transient network exception",
                    error=str(ex),
                    attempt=attempt,
                    url=url,
                )
                if attempt == max_retries:
                    raise NetworkException(f"Network failure after {max_retries} attempts.") from ex
                
                # Exponential backoff delay
                await asyncio.sleep(backoff_factor**attempt)
                
            except Exception as ex:
                if isinstance(ex, (RateLimitException, TokenExpiredException, ConnectionException, NetworkException, AuthenticationException)):
                    raise ex
                last_ex = ex
                logger.error("Unexpected error during REST call", error=str(ex))
                raise ConnectionException(f"REST client encounter error: {str(ex)}") from ex

        raise ConnectionException(f"Request failed: {str(last_ex)}")
