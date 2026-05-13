# -*- coding: utf-8 -*-
"""Unit tests for the generate_token endpoint in routes/system.py.

Covers portal_url selection, retry across multiple portals,
error classification (401/502/503), and disabled-auth bypass.
"""

import unittest.mock as mock
from unittest.mock import MagicMock

import httpx
import pytest
from fastapi import HTTPException
from models import AuthPortal, Settings
from routes.system import generate_token

from _httpx_mock import arcgis_error, http_error, json_response, patch_client


PORTAL_A = AuthPortal(portal_url="https://portal-a.example.com", group_id=None)
PORTAL_B = AuthPortal(portal_url="https://portal-b.example.com", group_id=None)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _token_response(token_value: str = "test-token") -> httpx.Response:
    return json_response({"token": token_value})


def _settings(portals=None, disable_auth=False):
    return Settings(
        title="Test",
        version="0.1",
        llm_model_name="test",
        emb_model_name="test",
        num_fel0=1,
        num_fel1=1,
        num_fel2=1,
        disable_auth=disable_auth,
        auth_portals=portals or [],
        feedback_provider="sqlite",
        feedback_kwargs={},
    )


def _form_data(username="user", password="pass"):
    fd = MagicMock()
    fd.username = username
    fd.password = password
    return fd


def _request():
    req = MagicMock()
    req.base_url = "http://localhost:8000/"
    req.session = {}
    return req


# ── Disabled auth ────────────────────────────────────────────────────────

class TestDisabledAuth:
    @pytest.mark.asyncio
    async def test_returns_dev_token(self):
        s = _settings(disable_auth=True)
        with mock.patch("routes.system.get_settings", return_value=s):
            result = await generate_token(_request(), _form_data(), portal_url=None)
        assert result["token_type"] == "bearer"
        assert "access_token" in result


# ── No portals configured ───────────────────────────────────────────────

class TestNoPortalsConfigured:
    @pytest.mark.asyncio
    async def test_raises_400(self):
        s = _settings(portals=[])
        with mock.patch("routes.system.get_settings", return_value=s):
            with pytest.raises(HTTPException) as exc_info:
                await generate_token(_request(), _form_data(), portal_url=None)
            assert exc_info.value.status_code == 400


# ── Portal URL selection ────────────────────────────────────────────────

class TestPortalUrlSelection:
    @pytest.mark.asyncio
    async def test_matching_portal_url_targets_that_portal(self):
        s = _settings(portals=[PORTAL_A, PORTAL_B])
        calls = []

        def handler(req):
            calls.append(str(req.url))
            return _token_response("tok-b")

        with mock.patch("routes.system.get_settings", return_value=s), \
             patch_client(handler):
            result = await generate_token(
                _request(), _form_data(),
                portal_url="https://portal-b.example.com",
            )

        assert result["access_token"] == "tok-b"
        assert len(calls) == 1
        assert "portal-b" in calls[0]

    @pytest.mark.asyncio
    async def test_unmatched_portal_url_raises_400(self):
        s = _settings(portals=[PORTAL_A])
        with mock.patch("routes.system.get_settings", return_value=s):
            with pytest.raises(HTTPException) as exc_info:
                await generate_token(
                    _request(), _form_data(),
                    portal_url="https://unknown.example.com",
                )
            assert exc_info.value.status_code == 400

    @pytest.mark.asyncio
    async def test_trailing_slash_in_portal_url_still_matches(self):
        s = _settings(portals=[PORTAL_A])

        with mock.patch("routes.system.get_settings", return_value=s), \
             patch_client(lambda req: _token_response("tok-a")):
            result = await generate_token(
                _request(), _form_data(),
                portal_url="https://portal-a.example.com/",
            )

        assert result["access_token"] == "tok-a"


# ── Retry across portals ────────────────────────────────────────────────

class TestRetryAcrossPortals:
    @pytest.mark.asyncio
    async def test_first_rejects_second_succeeds(self):
        s = _settings(portals=[PORTAL_A, PORTAL_B])

        def handler(req):
            if "portal-a" in str(req.url):
                return arcgis_error(401)
            return _token_response("tok-b")

        with mock.patch("routes.system.get_settings", return_value=s), \
             patch_client(handler):
            result = await generate_token(
                _request(), _form_data(), portal_url=None
            )

        assert result["access_token"] == "tok-b"

    @pytest.mark.asyncio
    async def test_stops_on_first_success(self):
        s = _settings(portals=[PORTAL_A, PORTAL_B])
        calls = []

        def handler(req):
            calls.append(str(req.url))
            return _token_response("tok-a")

        with mock.patch("routes.system.get_settings", return_value=s), \
             patch_client(handler):
            await generate_token(_request(), _form_data(), portal_url=None)

        assert len(calls) == 1


# ── Token stored in session ─────────────────────────────────────────────

class TestTokenStoredInSession:
    @pytest.mark.asyncio
    async def test_session_receives_token(self):
        s = _settings(portals=[PORTAL_A])
        req = _request()

        with mock.patch("routes.system.get_settings", return_value=s), \
             patch_client(lambda r: _token_response("session-tok")):
            await generate_token(req, _form_data(), portal_url=None)

        assert req.session["arcgis_token"] == "session-tok"


# ── Auth failure codes → 401 ────────────────────────────────────────────

class TestAuthFailureStatusMapping:
    @pytest.mark.asyncio
    @pytest.mark.parametrize("code", [400, 401, 403, 498, 499])
    async def testarcgis_error_code_maps_to_401(self, code):
        s = _settings(portals=[PORTAL_A])

        with mock.patch("routes.system.get_settings", return_value=s), \
             patch_client(lambda req: arcgis_error(code)):
            with pytest.raises(HTTPException) as exc_info:
                await generate_token(_request(), _form_data(), portal_url=None)
            assert exc_info.value.status_code == 401


# ── Upstream server errors → 502 ────────────────────────────────────────

class TestUpstreamServerError:
    @pytest.mark.asyncio
    async def test_arcgis_500_maps_to_502(self):
        s = _settings(portals=[PORTAL_A])

        with mock.patch("routes.system.get_settings", return_value=s), \
             patch_client(lambda req: arcgis_error(500)):
            with pytest.raises(HTTPException) as exc_info:
                await generate_token(_request(), _form_data(), portal_url=None)
            assert exc_info.value.status_code == 502

    @pytest.mark.asyncio
    async def test_http_500_maps_to_502(self):
        s = _settings(portals=[PORTAL_A])

        with mock.patch("routes.system.get_settings", return_value=s), \
             patch_client(lambda req: http_error(500)):
            with pytest.raises(HTTPException) as exc_info:
                await generate_token(_request(), _form_data(), portal_url=None)
            assert exc_info.value.status_code == 502


# ── Network errors → 503 ────────────────────────────────────────────────

class TestNetworkErrors:
    @pytest.mark.asyncio
    async def test_all_portals_unreachable_returns_503(self):
        s = _settings(portals=[PORTAL_A, PORTAL_B])

        def handler(req):
            raise httpx.ConnectError("Connection refused", request=req)

        with mock.patch("routes.system.get_settings", return_value=s), \
             patch_client(handler):
            with pytest.raises(HTTPException) as exc_info:
                await generate_token(_request(), _form_data(), portal_url=None)
            assert exc_info.value.status_code == 503

    @pytest.mark.asyncio
    async def test_network_error_then_auth_failure_returns_401(self):
        s = _settings(portals=[PORTAL_A, PORTAL_B])

        def handler(req):
            if "portal-a" in str(req.url):
                raise httpx.ConnectError("Connection refused", request=req)
            return arcgis_error(401)

        with mock.patch("routes.system.get_settings", return_value=s), \
             patch_client(handler):
            with pytest.raises(HTTPException) as exc_info:
                await generate_token(_request(), _form_data(), portal_url=None)
            assert exc_info.value.status_code == 401

    @pytest.mark.asyncio
    async def test_network_error_then_success_returns_token(self):
        s = _settings(portals=[PORTAL_A, PORTAL_B])

        def handler(req):
            if "portal-a" in str(req.url):
                raise httpx.ConnectError("Connection refused", request=req)
            return _token_response("recovered-tok")

        with mock.patch("routes.system.get_settings", return_value=s), \
             patch_client(handler):
            result = await generate_token(
                _request(), _form_data(), portal_url=None
            )

        assert result["access_token"] == "recovered-tok"


class TestInvalidResponse:
    @pytest.mark.asyncio
    async def test_non_json_body_returns_502(self):
        s = _settings(portals=[PORTAL_A])

        def handler(req):
            return httpx.Response(200, content=b"<html>Not JSON</html>")

        with mock.patch("routes.system.get_settings", return_value=s), \
             patch_client(handler):
            with pytest.raises(HTTPException) as exc_info:
                await generate_token(_request(), _form_data(), portal_url=None)
            assert exc_info.value.status_code == 502
            assert "Invalid token service response" in exc_info.value.detail

    @pytest.mark.asyncio
    async def test_invalid_response_then_auth_failure_returns_401(self):
        s = _settings(portals=[PORTAL_A, PORTAL_B])

        def handler(req):
            if "portal-a" in str(req.url):
                return httpx.Response(200, content=b"not json")
            return arcgis_error(401)

        with mock.patch("routes.system.get_settings", return_value=s), \
             patch_client(handler):
            with pytest.raises(HTTPException) as exc_info:
                await generate_token(_request(), _form_data(), portal_url=None)
            assert exc_info.value.status_code == 401

    @pytest.mark.asyncio
    async def test_invalid_response_then_success_returns_token(self):
        s = _settings(portals=[PORTAL_A, PORTAL_B])

        def handler(req):
            if "portal-a" in str(req.url):
                return httpx.Response(200, content=b"not json")
            return _token_response("recovered-tok")

        with mock.patch("routes.system.get_settings", return_value=s), \
             patch_client(handler):
            result = await generate_token(
                _request(), _form_data(), portal_url=None
            )

        assert result["access_token"] == "recovered-tok"
