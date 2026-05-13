# -*- coding: utf-8 -*-
"""System endpoints: health, settings, docs, favicon, admin SPA, token generation."""

import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Annotated

import httpx
from auth import DEV_TOKEN, VERIFY_SSL, verify_arcgis_token
from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.openapi.docs import get_swagger_ui_html
from fastapi.responses import FileResponse, HTMLResponse, RedirectResponse
from fastapi.security import OAuth2PasswordRequestForm
from models import ResponseHealth, Settings
from settings import get_settings

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

_FAVICON_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "static", "favicon.ico")
_ADMIN_BASE_DIR = os.path.realpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "admin", "dist"))

router = APIRouter()


# ---------------------------------------------------------------------------
# Home / Docs / Static
# ---------------------------------------------------------------------------


@router.get("/", include_in_schema=False)
async def home() -> RedirectResponse:
    """Redirect root URL to API documentation."""
    return RedirectResponse("/docs")


@router.get(
    "/health",
    description="Health Check",
    summary="Health Check",
    operation_id="get_health",
    response_model=ResponseHealth,
    tags=["System"],
)
async def get_health() -> ResponseHealth:
    """Return a health check response with UTC timestamp."""
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    return ResponseHealth(message="healthy", datetime=now)


@router.get(
    "/settings",
    description="Get the configuration settings",
    summary="Get the configuration settings",
    operation_id="get_settings",
    tags=["System"],
)
async def get_app_settings(
    settings: Settings = Depends(get_settings),
    token: str = Depends(verify_arcgis_token),
) -> Settings:
    return settings


@router.get("/docs", include_in_schema=False)
async def get_docs(
    request: Request,
) -> HTMLResponse:
    return get_swagger_ui_html(
        openapi_url="/openapi.json",
        title=request.app.title,
        swagger_favicon_url="/favicon.ico",
    )


@router.get("/favicon.ico", include_in_schema=False)
async def favicon() -> FileResponse:
    return FileResponse(
        path=_FAVICON_PATH,
        headers={
            "Content-Disposition": "attachment; filename=favicon.ico",
            "Cache-Control": "max-age=86400",
        },
    )


@router.get("/webapp-react", include_in_schema=False)
async def webapp_react_redirect() -> RedirectResponse:
    """Redirect /webapp-react to /webapp-react/ for proper SPA loading."""
    return RedirectResponse("/webapp-react/")


def _serve_admin(
    full_path: str = "",
) -> FileResponse:
    """Serve a file from the admin SPA dist directory, falling back to index.html."""
    base = Path(_ADMIN_BASE_DIR).resolve()
    if full_path:
        file_path = (base / full_path).resolve()
        if not file_path.is_relative_to(base):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid path",
            )
        if file_path.is_file():
            return FileResponse(file_path)
    index_path = base / "index.html"
    if index_path.is_file():
        return FileResponse(index_path)
    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail="Admin interface not found",
    )


@router.get("/admin/{full_path:path}", include_in_schema=False)
async def admin_spa(
    full_path: str,
):
    """Serve the admin SPA for all admin routes."""
    return _serve_admin(full_path)


@router.get("/admin", include_in_schema=False)
async def admin_root():
    return _serve_admin()


# ---------------------------------------------------------------------------
# Token Generation
# ---------------------------------------------------------------------------


@router.post(
    "/generateToken",
    tags=["System"],
)
async def generate_token(
    request: Request,
    form_data: Annotated[OAuth2PasswordRequestForm, Depends()],
    portal_url: str | None = None,
) -> dict:
    """Generate a Bearer token via ArcGIS generateToken REST operation.

    When multiple portals are configured, pass ``portal_url`` to target a
    specific portal.  Without it, all portals are tried in order.
    """
    settings = get_settings()

    if settings.disable_auth:
        return {
            "access_token": DEV_TOKEN,
            "token_type": "bearer",
        }

    if not settings.auth_portals:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No authentication portals configured",
        )

    if portal_url is not None:
        normalized = portal_url.rstrip("/")
        matched = [p for p in settings.auth_portals if p.portal_url.rstrip("/") == normalized]
        if not matched:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Provided portal_url does not match any configured portal.",
            )
        targets = matched
    else:
        targets = settings.auth_portals

    async with httpx.AsyncClient(timeout=httpx.Timeout(10.0), verify=VERIFY_SSL) as client:
        token = None
        had_request_error = False
        had_invalid_response = False
        last_status: int | None = None
        for p in targets:
            url = f"{p.portal_url}/sharing/rest/generateToken"
            try:
                response = await client.post(
                    url,
                    data={
                        "f": "json",
                        "username": form_data.username,
                        "password": form_data.password,
                        "client": "referer",
                        "referer": str(request.base_url),
                    },
                )
                response.raise_for_status()
                try:
                    results = response.json()
                except ValueError:
                    had_invalid_response = True
                    continue
                if "token" in results:
                    token = results["token"]
                    break
                # ArcGIS returned 200 but no token — treat as auth rejection
                last_status = results.get("error", {}).get("code", 401)
            except httpx.HTTPStatusError as e:
                last_status = e.response.status_code
                continue
            except httpx.RequestError:
                had_request_error = True
                continue

        if token is not None:
            request.session["arcgis_token"] = token
            return {
                "access_token": token,
                "token_type": "bearer",
            }

        # No portal yielded a token — pick the right error.
        # ArcGIS uses several codes for auth/client failures:
        # 400 (bad request/referer), 401/403 (invalid creds),
        # 498 (expired token), 499 (missing token).
        _AUTH_FAILURE_CODES = {400, 401, 403, 498, 499}
        if last_status is not None:
            if last_status in _AUTH_FAILURE_CODES:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Invalid ArcGIS credentials",
                )
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=f"ArcGIS token service error ({last_status})",
            )

        if had_invalid_response:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail="Invalid token service response",
            )

        if had_request_error:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Unable to reach any configured authentication portal",
            )

        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid ArcGIS credentials",
        )
