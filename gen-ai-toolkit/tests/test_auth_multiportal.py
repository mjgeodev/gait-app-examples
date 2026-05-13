# -*- coding: utf-8 -*-
"""Unit tests for _validate_token_against_portals in auth.py.

Covers multi-portal retry order, status mapping (401/502/503),
ArcGIS error codes, and network error handling.
"""

import httpx
import pytest
from fastapi import HTTPException
from auth import _validate_token_against_portals
from models import AuthPortal

from _httpx_mock import arcgis_error, http_error, json_response, patch_client

PORTAL_A = AuthPortal(portal_url="https://portal-a.example.com", group_id=None)
PORTAL_B = AuthPortal(portal_url="https://portal-b.example.com", group_id=None)


# ---------------------------------------------------------------------------
# Module-specific response helpers
# ---------------------------------------------------------------------------

def _user_response(username: str = "alice") -> httpx.Response:
    return json_response({"username": username, "groups": []})


# ── First portal accepted ───────────────────────────────────────────────

class TestFirstPortalAccepted:
    @pytest.mark.asyncio
    async def test_returns_user_and_portal(self):
        with patch_client(lambda req: _user_response("alice")):
            user, portal = await _validate_token_against_portals("tok", [PORTAL_A])

        assert user["username"] == "alice"
        assert portal is PORTAL_A


# ── Retry order ─────────────────────────────────────────────────────────

class TestRetryOrder:
    @pytest.mark.asyncio
    async def test_first_fails_second_succeeds(self):
        calls = []

        def handler(req):
            calls.append(str(req.url))
            if "portal-a" in str(req.url):
                return arcgis_error(401)
            return _user_response("bob")

        with patch_client(handler):
            user, portal = await _validate_token_against_portals(
                "tok", [PORTAL_A, PORTAL_B]
            )

        assert user["username"] == "bob"
        assert portal is PORTAL_B
        assert len(calls) == 2

    @pytest.mark.asyncio
    async def test_stops_on_first_success(self):
        calls = []

        def handler(req):
            calls.append(str(req.url))
            return _user_response("alice")

        with patch_client(handler):
            _, portal = await _validate_token_against_portals(
                "tok", [PORTAL_A, PORTAL_B]
            )

        assert portal is PORTAL_A
        assert len(calls) == 1


# ── Auth failure codes → 401 ────────────────────────────────────────────

class TestAuthFailureCodes:
    @pytest.mark.asyncio
    @pytest.mark.parametrize("code", [400, 401, 403, 498, 499])
    async def testarcgis_error_code_maps_to_401(self, code):
        with patch_client(lambda req: arcgis_error(code)):
            with pytest.raises(HTTPException) as exc_info:
                await _validate_token_against_portals("tok", [PORTAL_A])
            assert exc_info.value.status_code == 401

    @pytest.mark.asyncio
    @pytest.mark.parametrize("code", [400, 401, 403])
    async def test_http_status_error_maps_to_401(self, code):
        with patch_client(lambda req: http_error(code)):
            with pytest.raises(HTTPException) as exc_info:
                await _validate_token_against_portals("tok", [PORTAL_A])
            assert exc_info.value.status_code == 401


# ── Upstream server errors → 502 ────────────────────────────────────────

class TestUpstreamServerError:
    @pytest.mark.asyncio
    async def test_arcgis_500_error_maps_to_502(self):
        with patch_client(lambda req: arcgis_error(500)):
            with pytest.raises(HTTPException) as exc_info:
                await _validate_token_against_portals("tok", [PORTAL_A])
            assert exc_info.value.status_code == 502

    @pytest.mark.asyncio
    async def test_http_500_maps_to_502(self):
        with patch_client(lambda req: http_error(500)):
            with pytest.raises(HTTPException) as exc_info:
                await _validate_token_against_portals("tok", [PORTAL_A])
            assert exc_info.value.status_code == 502


# ── Network errors → 503 ────────────────────────────────────────────────

class TestNetworkErrors:
    @pytest.mark.asyncio
    async def test_all_portals_unreachable_returns_503(self):
        def handler(req):
            raise httpx.ConnectError("Connection refused", request=req)

        with patch_client(handler):
            with pytest.raises(HTTPException) as exc_info:
                await _validate_token_against_portals("tok", [PORTAL_A, PORTAL_B])
            assert exc_info.value.status_code == 503

    @pytest.mark.asyncio
    async def test_network_error_then_auth_failure_returns_401(self):
        """Explicit rejection takes precedence over unreachable portals."""

        def handler(req):
            if "portal-a" in str(req.url):
                raise httpx.ConnectError("Connection refused", request=req)
            return arcgis_error(401)

        with patch_client(handler):
            with pytest.raises(HTTPException) as exc_info:
                await _validate_token_against_portals("tok", [PORTAL_A, PORTAL_B])
            assert exc_info.value.status_code == 401

    @pytest.mark.asyncio
    async def test_network_error_then_success_returns_user(self):
        def handler(req):
            if "portal-a" in str(req.url):
                raise httpx.ConnectError("Connection refused", request=req)
            return _user_response("bob")

        with patch_client(handler):
            user, portal = await _validate_token_against_portals(
                "tok", [PORTAL_A, PORTAL_B]
            )
        assert user["username"] == "bob"
        assert portal is PORTAL_B


# ── Invalid response (non-JSON / malformed body) → 502 ──────────────────

class TestInvalidResponse:
    @pytest.mark.asyncio
    async def test_non_json_body_returns_502(self):
        def handler(req):
            return httpx.Response(200, content=b"<html>Not JSON</html>")

        with patch_client(handler):
            with pytest.raises(HTTPException) as exc_info:
                await _validate_token_against_portals("tok", [PORTAL_A])
            assert exc_info.value.status_code == 502
            assert "Invalid authentication service response" in exc_info.value.detail

    @pytest.mark.asyncio
    async def test_invalid_response_then_auth_failure_returns_401(self):
        """Explicit auth rejection takes precedence over invalid response."""

        def handler(req):
            if "portal-a" in str(req.url):
                return httpx.Response(200, content=b"not json")
            return arcgis_error(401)

        with patch_client(handler):
            with pytest.raises(HTTPException) as exc_info:
                await _validate_token_against_portals("tok", [PORTAL_A, PORTAL_B])
            assert exc_info.value.status_code == 401

    @pytest.mark.asyncio
    async def test_invalid_response_then_success_returns_user(self):
        def handler(req):
            if "portal-a" in str(req.url):
                return httpx.Response(200, content=b"not json")
            return _user_response("bob")

        with patch_client(handler):
            user, portal = await _validate_token_against_portals(
                "tok", [PORTAL_A, PORTAL_B]
            )
        assert user["username"] == "bob"
        assert portal is PORTAL_B


# ── Empty portals ────────────────────────────────────────────────────────

class TestEmptyPortals:
    @pytest.mark.asyncio
    async def test_no_portals_raises_500(self):
        with pytest.raises(HTTPException) as exc_info:
            await _validate_token_against_portals("tok", [])
        assert exc_info.value.status_code == 500
