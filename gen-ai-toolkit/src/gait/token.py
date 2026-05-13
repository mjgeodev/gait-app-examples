import logging
import os
import threading
import time
from abc import ABC, abstractmethod
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Dict, Optional
from urllib.parse import urlparse

import requests
import typer
import tempfile
from contextlib import suppress

from .monad import Empty, Option, Some


class AzureADToken:
    """Utilities for managing Azure AD tokens."""

    @staticmethod
    def augment_params(
            params: Dict[str, Any],
    ) -> Dict[str, Any]:
        """Augment params with Azure AD token if available.

        Reads the Azure AD token from the file specified by AZURE_AD_TOKEN_PATH
        environment variable and adds it to the params dictionary if it's not
        a simulator token (starting with 'mgr-').

        :param params: The parameters dictionary to augment.
        :return: The augmented params dictionary.
        """
        if "AZURE_AD_TOKEN_PATH" in os.environ and os.path.exists(os.environ["AZURE_AD_TOKEN_PATH"]):
            with open(os.environ["AZURE_AD_TOKEN_PATH"], "r") as fp:
                azure_ad_token = fp.read().strip()
                # Skip tokens from the gait token simulator
                if not azure_ad_token.startswith("mgr-"):
                    params["azure_ad_token"] = azure_ad_token
        return params


class TokenManagerABC(ABC):
    """Abstract base class for token managers"""

    @abstractmethod
    def __call__(
            self,
            *args,
            **kwargs,
    ) -> Option:
        """Get a token"""
        pass


class TokenManagerNoop(TokenManagerABC):
    def __call__(
            self,
            *args,
            **kwargs,
    ) -> Option:
        return Empty()


class TokenManagerURL(TokenManagerABC):
    """Manages Bearer tokens with automatic refresh.
    POST to <TOKEN_API_URL> with header key api-hey:<TOKEN_API_TOKEN> to get a token value.
    """

    def __init__(
            self,
            token_api_url: Optional[str] = None,
            token_api_key: Optional[str] = None,
            token_api_minutes: Optional[int] = None,
    ):
        """Initialize the token manager.

        :param token_api_url: URL to the token API.
        :param token_api_key: Header api-key value on POST.
        :param token_api_minutes: API token refresh interval.
        """
        self._logger = logging.getLogger(__name__)
        self.token_api_url = token_api_url or os.environ.get("TOKEN_API_URL", "http://localhost:8001/token")
        self.token_api_key = token_api_key or os.environ.get("TOKEN_API_KEY", "token-api-key")
        self.token_api_minutes = token_api_minutes or int(os.environ.get("TOKEN_API_MINUTES", "50"))

        # Input validation
        self._validate_inputs()

        self._token = None
        self._token_expires_at = None
        self._lock = threading.Lock()
        self._request_timeout = 30  # seconds
        self._max_retries = 3
        self._base_delay = 1  # seconds for exponential backoff

    def _validate_inputs(
            self,
    ) -> None:
        """Validate URL and API key inputs"""
        if self.token_api_url is None or self.token_api_key is None:
            self._logger.error("TOKEN_API_URL and TOKEN_API_KEY must be set")
            raise ValueError("TOKEN_API_URL and TOKEN_API_KEY must be set")

        # Validate URL format
        try:
            parsed_url = urlparse(self.token_api_url)
            if not all([parsed_url.scheme, parsed_url.netloc]):
                raise ValueError("Invalid URL format")
            if parsed_url.scheme not in ['http', 'https']:
                raise ValueError("URL must use HTTP or HTTPS")
        except Exception:
            self._logger.error("Invalid TOKEN_API_URL format")
            raise ValueError("Invalid TOKEN_API_URL format")

        # Validate API key format (basic check for non-empty string)
        if not isinstance(self.token_api_key, str) or len(self.token_api_key.strip()) == 0:
            self._logger.error("Invalid TOKEN_API_KEY format")
            raise ValueError("Invalid TOKEN_API_KEY format")

        # Validate minutes parameter
        if self.token_api_minutes <= 0 or self.token_api_minutes > 120:
            self._logger.error("TOKEN_API_MINUTES must be between 1 and 120")
            raise ValueError("TOKEN_API_MINUTES must be between 1 and 120")

    @staticmethod
    def _validate_token_response(
            response_data: Dict[str, Any],
    ) -> None:
        """Validate token response structure"""
        required_fields = ['token', 'exp']
        for field in required_fields:
            if field not in response_data:
                raise ValueError(f"Missing required field '{field}' in token response")

        if not isinstance(response_data['token'], str) or not response_data['token'].strip():
            raise ValueError("Invalid token format in response")

        if not isinstance(response_data['exp'], (int, float)):
            raise ValueError("Invalid expiration timestamp in response")

    def _fetch_new_token_with_retry(
            self,
    ) -> Dict[str, Any]:
        """Fetch token with exponential backoff retry logic"""
        last_exception = None

        for attempt in range(self._max_retries):
            try:
                return self._fetch_new_token()
            except requests.exceptions.RequestException as e:
                last_exception = e
                if attempt < self._max_retries - 1:
                    delay = self._base_delay * (2 ** attempt)
                    self._logger.warning(f"Token fetch attempt {attempt + 1} failed, retrying in {delay}s")
                    time.sleep(delay)
                else:
                    self._logger.error("All token fetch attempts failed")

        raise last_exception

    def _fetch_new_token(
            self,
    ) -> Dict[str, Any]:
        """Fetch a new Bearer token from the API"""
        headers = {
            "api-key": self.token_api_key,
            "Content-Type": "application/json",
            "User-Agent": "TokenManager/1.0"
        }

        try:
            response = requests.post(
                self.token_api_url,
                headers=headers,
                timeout=self._request_timeout,
                verify=True  # Enforce SSL verification
            )
            response.raise_for_status()

            token_data = response.json()
            self._validate_token_response(token_data)

            # Store only the token and expiration time
            self._token = token_data["token"]
            exp_timestamp = token_data["exp"]
            self._token_expires_at = datetime.fromtimestamp(exp_timestamp) - timedelta(minutes=self.token_api_minutes)

            return {"token": self._token, "exp": exp_timestamp}

        except requests.exceptions.Timeout:
            self._logger.error("Token API request timed out")
            raise ValueError("Token API request timed out")
        except requests.exceptions.SSLError:
            self._logger.error("SSL verification failed for token API")
            raise ValueError("SSL verification failed for token API")
        except requests.exceptions.ConnectionError:
            self._logger.error(f"Failed to connect to token API {self.token_api_url}")
            raise ValueError(f"Failed to connect to token API {self.token_api_url}")
        except requests.exceptions.HTTPError as e:
            # Sanitize error message to avoid leaking sensitive info
            if e.response.status_code == 401:
                self._logger.error("Authentication failed with token API")
                raise ValueError("Authentication failed with token API")
            elif e.response.status_code == 403:
                self._logger.error("Access forbidden to token API")
                raise ValueError("Access forbidden to token API")
            else:
                self._logger.error(f"HTTP error {e.response.status_code} from token API")
                raise ValueError(f"HTTP error {e.response.status_code} from token API")
        except ValueError:
            # Re-raise validation errors
            raise
        except Exception:
            self._logger.error("Unexpected error during token fetch")
            raise ValueError("Unexpected error during token fetch")

    def __call__(
            self,
            *args,
            **kwargs,
    ) -> Option:
        """Get a valid Bearer token, refreshing if necessary"""
        with self._lock:
            # if (self._token is None or
            #         self._token_expires_at is None or
            #         datetime.now() >= self._token_expires_at):

            # typer.echo("Refreshing token...")
            self._logger.info("Refreshing token")
            try:
                self._fetch_new_token_with_retry()
                return Some(self._token) if self._token else Empty()
            except Exception as e:
                self._logger.error(f"Failed to refresh token: {str(e)}")
                return Empty()


def main():
    """Main entry point for the CLI"""
    app = typer.Typer()

    @app.command()
    def fetch_token(
            url: str = typer.Option(
                os.environ.get("TOKEN_API_URL"),
                "--url",
                "-u",
                help="Token API URL."
            ),
            key: str = typer.Option(
                os.environ.get("TOKEN_API_KEY"),
                "--key",
                "-k",
                help="Token API key."
            ),
            delay: int = typer.Option(
                50,
                "--delay",
                "-d",
                help="Token refresh delay in minutes."
            ),
            output: str = typer.Option(
                os.environ.get("AZURE_AD_TOKEN_PATH", "token.txt"),
                "--output",
                "-o",
                help="Output file path to save the token."
            ),
    ):
        """Fetch and save an azure_ad_token to a file using TokenManagerURL"""
        temp_path = None
        try:
            token_manager = TokenManagerURL(
                token_api_url=url,
                token_api_key=key,
                token_api_minutes=delay
            )

            token_option = token_manager()

            if token_option.is_some():
                token = token_option.get()
                filepath = Path(output)
                temp_fd, temp_path = tempfile.mkstemp(
                    dir=filepath.parent,
                    prefix=f".{filepath.name}.",
                    suffix=".tmp"
                )
                with os.fdopen(temp_fd, 'w') as f:
                    f.write(token)
                    f.flush()
                    os.fsync(f.fileno())  # Force write to disk

                # Atomically rename it (overwrites destination)
                os.replace(temp_path, filepath)  # Atomic on both POSIX and Windows
                temp_path = None

                # filepath.write_text(token)
                typer.echo(f"Token successfully saved to {filepath}")
            else:
                typer.echo("Failed to retrieve token", err=True)
                raise typer.Exit(1)

        except Exception as e:
            typer.echo(f"Error: {e}", err=True)
            raise typer.Exit(1)
        finally:
            if temp_path:
                with suppress(Exception):
                    os.unlink(temp_path)

    app()


if __name__ == "__main__":
    main()
