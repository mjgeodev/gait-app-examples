# -*- coding: utf-8 -*-
"""Shared httpx transport-mocking utilities for async endpoint tests."""

import json
import unittest.mock as mock

import httpx


class MockTransport(httpx.AsyncBaseTransport):
    """Async transport that delegates to a sync callback."""

    def __init__(self, handler):
        self._handler = handler

    async def handle_async_request(self, request: httpx.Request) -> httpx.Response:
        response = self._handler(request)
        response.request = request
        return response


def patch_client(handler):
    """Context-manager that swaps httpx.AsyncClient's transport."""
    transport = MockTransport(handler)
    original_init = httpx.AsyncClient.__init__

    def patched_init(self, *args, **kwargs):
        kwargs.pop("timeout", None)
        kwargs.pop("verify", None)
        original_init(self, *args, transport=transport, **kwargs)

    return mock.patch.object(httpx.AsyncClient, "__init__", patched_init)


def json_response(body: dict, status_code: int = 200) -> httpx.Response:
    return httpx.Response(status_code, content=json.dumps(body).encode())


def arcgis_error(code: int) -> httpx.Response:
    return json_response({"error": {"code": code, "message": "err"}})


def http_error(status_code: int) -> httpx.Response:
    return httpx.Response(status_code)
