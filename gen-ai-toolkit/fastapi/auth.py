# -*- coding: utf-8 -*-
"""Authentication dependencies for the GAIT FastAPI application."""

import os
import uuid

import httpx
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import OAuth2PasswordBearer

from models import AuthPortal, Settings
from settings import get_settings

DEV_TOKEN = str(uuid.uuid4())

VERIFY_SSL = os.getenv("ARCGIS_VERIFY_SSL", "False").lower() == "true"

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="generateToken", auto_error=False)


async def _validate_token_against_portals(
    token: str,
    portals: list[AuthPortal],
) -> tuple[dict, AuthPortal]:
    """Try to validate *token* against each configured portal in order.

    Returns a ``(user_info, matched_portal)`` tuple from the first portal
    that recognises the token.  Raises :class:`HTTPException` only when
    **all** portals reject it.
    """
    if not portals:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Server misconfiguration: no authentication portals configured",
        )

    last_status: int | None = None
    had_request_error = False
    had_invalid_response = False

    async with httpx.AsyncClient(timeout=httpx.Timeout(10.0), verify=VERIFY_SSL) as client:
        for portal in portals:
            try:
                url = f"{portal.portal_url}/sharing/rest/community/self"
                response = await client.get(url, params={"f": "json", "token": token})
                response.raise_for_status()
                user_info = response.json()
            except httpx.HTTPStatusError as e:
                last_status = e.response.status_code
                continue
            except httpx.RequestError:
                had_request_error = True
                continue
            except ValueError:
                had_invalid_response = True
                continue

            if "error" in user_info:
                last_status = user_info["error"].get("code", 401)
                continue

            return user_info, portal

    # None of the portals accepted the token.
    # ArcGIS uses several codes for auth/client failures:
    # 400 (bad request/referer), 401/403 (invalid creds),
    # 498 (expired token), 499 (missing token).
    _AUTH_FAILURE_CODES = {400, 401, 403, 498, 499}
    if last_status is not None:
        if last_status in _AUTH_FAILURE_CODES:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid or expired token",
            )
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"ArcGIS auth service error ({last_status})",
        )

    # No portal returned an HTTP or ArcGIS-level status at all.
    if had_invalid_response:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Invalid authentication service response",
        )

    if had_request_error:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Unable to reach any configured authentication portal",
        )

    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or expired token",
    )


async def verify_arcgis_token(
        request: Request,
        token: str = Depends(oauth2_scheme),
        settings: Settings = Depends(get_settings),
) -> str | None:
    """Validate Bearer token against ArcGIS and return user info.

    Falls back to a session-scoped token when no Authorization header is
    present, so that browser-based flows that called /generateToken can
    make subsequent requests without resending credentials.

    :param request: The incoming request (used for session-scoped token fallback).
    :param token: Bearer token string
    :param settings: Injected application settings
    :raises HTTPException: On invalid/expired token or permission denial
    """

    if settings.disable_auth and (token == DEV_TOKEN or token is None):
        request.state.auth_portal = settings.auth_portals[0] if settings.auth_portals else None
        return token

    if token is None:
        token = request.session.get("arcgis_token")

    if token is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing bearer token. Include an Authorization header or generate a session token via /generateToken.",
        )

    user_info, matched_portal = await _validate_token_against_portals(
        token, settings.auth_portals
    )

    request.state.auth_portal = matched_portal

    if matched_portal.group_id:
        user_groups = user_info.get("groups", [])
        user_group_ids = {g.get("id") for g in user_groups}
        if matched_portal.group_id not in user_group_ids:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="User not in required group",
            )

    return token  # user_info.get("username", "no-user")
