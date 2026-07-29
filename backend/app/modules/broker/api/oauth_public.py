"""Public Upstox OAuth callback (no JWT — browser redirect from Upstox)."""

from __future__ import annotations

from typing import Annotated
from urllib.parse import urlencode

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import RedirectResponse

from backend.app.core.dependency_injection.container import Container, get_container

router = APIRouter(prefix="/broker", tags=["Broker OAuth"])
ContainerDep = Annotated[Container, Depends(get_container)]


def _frontend_redirect(container: Container, *, ok: bool, detail: str = "") -> str:
    base = (container.settings.oauth_frontend_redirect_url or "").strip()
    if not base:
        origins = container.settings.cors_origin_list
        base = f"{origins[0].rstrip('/')}/broker/connected" if origins else "/"
    params: dict[str, str] = {"broker": "upstox", "status": "success" if ok else "error"}
    if detail:
        params["detail"] = detail[:200]
    sep = "&" if "?" in base else "?"
    return f"{base}{sep}{urlencode(params)}"


@router.get("/callback")
async def oauth_callback(
    container: ContainerDep,
    code: str | None = Query(default=None),
    state: str | None = Query(default=None),
    error: str | None = Query(default=None),
    error_description: str | None = Query(default=None),
):
    """Upstox redirects here after login. Public on purpose (no Authorization header).

    Security: validates signed ``state`` issued by authenticated ``GET /broker/login``.
    On success redirects the browser to the frontend success URL.
    """
    if error:
        return RedirectResponse(
            url=_frontend_redirect(
                container,
                ok=False,
                detail=error_description or error,
            ),
            status_code=status.HTTP_302_FOUND,
        )

    if not code:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Missing authorization code",
        )

    user_id = container.broker_oauth_service.validate_oauth_state(state)
    if user_id is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired OAuth state. Start login again from the app.",
        )

    try:
        token = await container.broker_connection.authenticate(code)
        return RedirectResponse(
            url=_frontend_redirect(
                container,
                ok=True,
                detail=f"connected expires_at={token.expires_at.isoformat()}",
            ),
            status_code=status.HTTP_302_FOUND,
        )
    except Exception:
        return RedirectResponse(
            url=_frontend_redirect(container, ok=False, detail="token_exchange_failed"),
            status_code=status.HTTP_302_FOUND,
        )
