"""
copilot/copilot_params.py — CopilotParamsFactory for GAIT

Implements GAIT's ParamsCallable interface to authenticate agents against
GitHub Copilot Enterprise/Business API. Handles OAuth token → short-lived
Copilot API token exchange with automatic refresh.

Activation:
    Set environment variable:
        GAIT_PARAMS_FACTORY=copilot.copilot_params.CopilotParamsFactory

    Or pass directly to an Agent:
        agent = Agent(model="openai/claude-sonnet-4",
                      parameters_callable=CopilotParamsFactory())
"""

from __future__ import annotations

import json
import os
import threading
import urllib.request
import urllib.error
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, Optional

from gait.params_factory import ParamsCallable

# ── Locate copilot/.env relative to this file ─────────────────────────────
_COPILOT_ENV_FILE = Path(__file__).resolve().parent / ".env"

COPILOT_TOKEN_EXCHANGE_URL = "https://api.github.com/copilot_internal/v2/token"
_REFRESH_BUFFER_SECONDS = 120  # refresh 2 min before expiry

# Headers required by the Copilot API
_COPILOT_HEADERS = {
    "Editor-Version": "vscode/1.96.0",
    "Editor-Plugin-Version": "copilot-chat/0.24.2025",
    "Copilot-Integration-Id": "vscode-chat",
    "User-Agent": "GitHubCopilotChat/1.250.0",
}


def _load_oauth_token() -> str:
    """Load the OAuth token from copilot/.env or the environment."""
    # First check env var
    token = os.environ.get("COPILOT_OAUTH_TOKEN", "").strip()
    if token:
        return token

    # Then check copilot/.env file
    if _COPILOT_ENV_FILE.exists():
        for line in _COPILOT_ENV_FILE.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            if key.strip() == "COPILOT_OAUTH_TOKEN":
                return value.strip()

    raise RuntimeError(
        "COPILOT_OAUTH_TOKEN not found. "
        "Run: python copilot/auth_setup.py"
    )


# ── Module-level token manager singleton ──────────────────────────────────
# GAIT's ParamsFactory creates a NEW instance of our class on every call
# (see params_factory.py line 85: `instance = callable_obj()`).
# Token state must live at module level so it persists across instances.

class _CopilotTokenManager:
    """Thread-safe manager for Copilot API token exchange and caching."""

    def __init__(self) -> None:
        self._oauth_token: Optional[str] = None
        self._copilot_token: Optional[str] = None
        self._api_endpoint: Optional[str] = None
        self._expires_at: Optional[datetime] = None
        self._lock = threading.Lock()

    def _ensure_oauth(self) -> str:
        if not self._oauth_token:
            self._oauth_token = _load_oauth_token()
        return self._oauth_token

    def _needs_refresh(self) -> bool:
        if not self._copilot_token or not self._expires_at:
            return True
        now = datetime.now(timezone.utc)
        exp = self._expires_at if self._expires_at.tzinfo else self._expires_at.replace(tzinfo=timezone.utc)
        return (exp - now).total_seconds() < _REFRESH_BUFFER_SECONDS

    def _exchange_token(self) -> None:
        """Exchange OAuth token for a short-lived Copilot API token."""
        oauth = self._ensure_oauth()
        headers = {
            "Authorization": f"token {oauth}",
            "Accept": "application/json",
            **_COPILOT_HEADERS,
        }

        req = urllib.request.Request(
            COPILOT_TOKEN_EXCHANGE_URL,
            headers=headers,
            method="GET",
        )

        try:
            with urllib.request.urlopen(req, timeout=15) as resp:
                data = json.loads(resp.read())
        except urllib.error.HTTPError as e:
            if e.code == 401:
                raise RuntimeError(
                    "Copilot token exchange returned 401. "
                    "Run 'python copilot/auth_setup.py' to refresh the OAuth token."
                ) from e
            raise RuntimeError(
                f"Copilot token exchange failed ({e.code}): "
                f"{e.read().decode('utf-8', errors='replace')[:300]}"
            ) from e

        self._copilot_token = data["token"]

        # Parse expiry
        exp = data.get("expires_at")
        if isinstance(exp, (int, float)):
            self._expires_at = datetime.fromtimestamp(exp, tz=timezone.utc)
        elif isinstance(exp, str):
            try:
                self._expires_at = datetime.fromisoformat(exp.replace("Z", "+00:00"))
            except ValueError:
                self._expires_at = datetime.now(timezone.utc) + timedelta(minutes=25)
        else:
            self._expires_at = datetime.now(timezone.utc) + timedelta(minutes=25)

        # Extract API endpoint
        endpoints = data.get("endpoints", {})
        self._api_endpoint = endpoints.get("api", "https://api.business.githubcopilot.com")

    def get_token(self) -> str:
        """Get a valid Copilot API token, refreshing if needed. Thread-safe."""
        if not self._needs_refresh():
            return self._copilot_token  # type: ignore
        with self._lock:
            if self._needs_refresh():
                self._exchange_token()
            return self._copilot_token  # type: ignore

    def get_endpoint(self) -> str:
        """Get the Copilot API endpoint, refreshing token if needed."""
        if not self._needs_refresh():
            return self._api_endpoint or "https://api.business.githubcopilot.com"
        with self._lock:
            if self._needs_refresh():
                self._exchange_token()
            return self._api_endpoint or "https://api.business.githubcopilot.com"


# Singleton — survives across CopilotParamsFactory instances
_token_mgr = _CopilotTokenManager()


class CopilotParamsFactory(ParamsCallable):
    """ParamsCallable that injects Copilot Enterprise credentials.

    Delegates to a module-level token manager singleton so that cached tokens
    persist even when GAIT creates a new instance per call (via GAIT_PARAMS_FACTORY).
    """

    def __call__(
        self,
        params: Dict[str, Any],
    ) -> Dict[str, Any]:
        """Inject Copilot credentials into the LiteLLM params dict.

        :param params: The params dict built by Agent before calling completion().
        :return: The augmented params dict with Copilot auth.
        """
        token = _token_mgr.get_token()
        endpoint = _token_mgr.get_endpoint()

        params["api_key"] = token
        params["api_base"] = endpoint
        params["extra_headers"] = {
            **params.get("extra_headers", {}),
            **_COPILOT_HEADERS,
        }

        return params
