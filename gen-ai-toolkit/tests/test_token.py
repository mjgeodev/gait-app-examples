#!/usr/bin/env python3

import os
import time
from datetime import datetime, timedelta
from unittest.mock import Mock, patch

import pytest
import requests

from src.gait.monad import Empty, Some
from src.gait.token import TokenManagerNoop, TokenManagerURL


class TestTokenManagerNoop:
    def test_noop_returns_empty(
            self,
    ):
        """Test TokenManagerNoop always returns Empty."""
        manager = TokenManagerNoop()
        result = manager()
        assert isinstance(result, Empty)
        assert result.is_empty()


class TestTokenManagerURLInitialization:
    def test_initialization_with_valid_parameters(
            self,
    ):
        """Test TokenManagerURL initializes with valid parameters."""
        manager = TokenManagerURL(
            token_api_url="https://example.com/token",
            token_api_key="test-key-123",
            token_api_minutes=30
        )
        assert manager.token_api_url == "https://example.com/token"
        assert manager.token_api_key == "test-key-123"
        assert manager.token_api_minutes == 30

    def test_initialization_from_environment_variables(
            self,
    ):
        """Test TokenManagerURL reads from environment variables."""
        with patch.dict(os.environ, {
            "TOKEN_API_URL": "https://env.example.com/token",
            "TOKEN_API_KEY": "env-key-456",
            "TOKEN_API_MINUTES": "45"
        }):
            manager = TokenManagerURL()
            assert manager.token_api_url == "https://env.example.com/token"
            assert manager.token_api_key == "env-key-456"
            assert manager.token_api_minutes == 45

    def test_initialization_with_missing_url_raises_error(
            self,
    ):
        """Test initialization fails when URL is missing."""
        with pytest.raises(ValueError, match="TOKEN_API_URL and TOKEN_API_KEY must be set"):
            TokenManagerURL(
                token_api_url=None,
                token_api_key="test-key",
                token_api_minutes=30
            )

    def test_initialization_with_missing_key_raises_error(
            self,
    ):
        """Test initialization fails when API key is missing."""
        with pytest.raises(ValueError, match="TOKEN_API_URL and TOKEN_API_KEY must be set"):
            TokenManagerURL(
                token_api_url="https://example.com/token",
                token_api_key=None,
                token_api_minutes=30
            )

    def test_initialization_with_invalid_url_format(
            self,
    ):
        """Test initialization fails with invalid URL format."""
        with pytest.raises(ValueError, match="Invalid TOKEN_API_URL format"):
            TokenManagerURL(
                token_api_url="not-a-url",
                token_api_key="test-key",
                token_api_minutes=30
            )

    def test_initialization_with_invalid_url_scheme(
            self,
    ):
        """Test initialization fails with non-HTTP(S) URL scheme.

        Note: The specific error is caught and converted to generic message.
        """
        with pytest.raises(ValueError, match="Invalid TOKEN_API_URL format"):
            TokenManagerURL(
                token_api_url="ftp://example.com/token",
                token_api_key="test-key",
                token_api_minutes=30
            )

    def test_initialization_with_empty_api_key(
            self,
    ):
        """Test initialization fails with empty API key."""
        with pytest.raises(ValueError, match="Invalid TOKEN_API_KEY format"):
            TokenManagerURL(
                token_api_url="https://example.com/token",
                token_api_key="   ",
                token_api_minutes=30
            )

    def test_initialization_with_zero_minutes(
            self,
    ):
        """Test initialization with zero minutes uses default value.

        Note: Due to 'or' operator in code, zero gets replaced with default (50).
        This is a potential bug - should use 'if is not None' check instead.
        """
        manager = TokenManagerURL(
            token_api_url="https://example.com/token",
            token_api_key="test-key",
            token_api_minutes=0
        )
        # Zero gets replaced with default value (50) due to 'or' operator
        assert manager.token_api_minutes == 50

    def test_initialization_with_negative_minutes(
            self,
    ):
        """Test initialization fails with negative minutes."""
        with pytest.raises(ValueError, match="TOKEN_API_MINUTES must be between 1 and 120"):
            TokenManagerURL(
                token_api_url="https://example.com/token",
                token_api_key="test-key",
                token_api_minutes=-10
            )

    def test_initialization_with_excessive_minutes(
            self,
    ):
        """Test initialization fails with minutes > 120."""
        with pytest.raises(ValueError, match="TOKEN_API_MINUTES must be between 1 and 120"):
            TokenManagerURL(
                token_api_url="https://example.com/token",
                token_api_key="test-key",
                token_api_minutes=150
            )


class TestTokenManagerURLValidation:
    def test_validate_token_response_with_valid_data(
            self,
    ):
        """Test token response validation passes with valid data."""
        response_data = {
            "token": "valid-token-123",
            "exp": 1234567890
        }
        # Should not raise
        TokenManagerURL._validate_token_response(response_data)

    def test_validate_token_response_missing_token_field(
            self,
    ):
        """Test validation fails when token field is missing."""
        response_data = {"exp": 1234567890}
        with pytest.raises(ValueError, match="Missing required field 'token'"):
            TokenManagerURL._validate_token_response(response_data)

    def test_validate_token_response_missing_exp_field(
            self,
    ):
        """Test validation fails when exp field is missing."""
        response_data = {"token": "valid-token"}
        with pytest.raises(ValueError, match="Missing required field 'exp'"):
            TokenManagerURL._validate_token_response(response_data)

    def test_validate_token_response_empty_token(
            self,
    ):
        """Test validation fails with empty token string."""
        response_data = {
            "token": "   ",
            "exp": 1234567890
        }
        with pytest.raises(ValueError, match="Invalid token format in response"):
            TokenManagerURL._validate_token_response(response_data)

    def test_validate_token_response_non_string_token(
            self,
    ):
        """Test validation fails with non-string token."""
        response_data = {
            "token": 12345,
            "exp": 1234567890
        }
        with pytest.raises(ValueError, match="Invalid token format in response"):
            TokenManagerURL._validate_token_response(response_data)

    def test_validate_token_response_invalid_exp_type(
            self,
    ):
        """Test validation fails with invalid expiration type."""
        response_data = {
            "token": "valid-token",
            "exp": "not-a-number"
        }
        with pytest.raises(ValueError, match="Invalid expiration timestamp in response"):
            TokenManagerURL._validate_token_response(response_data)


class TestTokenManagerURLTokenFetching:
    @patch('src.gait.token.requests.post')
    def test_fetch_new_token_success(
            self,
            mock_post,
    ):
        """Test successful token fetch."""
        # Mock successful response
        mock_response = Mock()
        mock_response.json.return_value = {
            "token": "bearer-token-xyz",
            "exp": (datetime.now() + timedelta(hours=1)).timestamp()
        }
        mock_response.raise_for_status = Mock()
        mock_post.return_value = mock_response

        manager = TokenManagerURL(
            token_api_url="https://example.com/token",
            token_api_key="test-key",
            token_api_minutes=30
        )

        result = manager._fetch_new_token()

        assert result["token"] == "bearer-token-xyz"
        assert manager._token == "bearer-token-xyz"
        assert manager._token_expires_at is not None

        # Verify request was made correctly
        mock_post.assert_called_once()
        call_kwargs = mock_post.call_args.kwargs
        assert call_kwargs["headers"]["api-key"] == "test-key"
        assert call_kwargs["timeout"] == 30
        assert call_kwargs["verify"] is True

    @patch('src.gait.token.requests.post')
    def test_fetch_new_token_timeout_error(
            self,
            mock_post,
    ):
        """Test token fetch handles timeout errors."""
        mock_post.side_effect = requests.exceptions.Timeout()

        manager = TokenManagerURL(
            token_api_url="https://example.com/token",
            token_api_key="test-key",
            token_api_minutes=30
        )

        with pytest.raises(ValueError, match="Token API request timed out"):
            manager._fetch_new_token()

    @patch('src.gait.token.requests.post')
    def test_fetch_new_token_ssl_error(
            self,
            mock_post,
    ):
        """Test token fetch handles SSL errors."""
        mock_post.side_effect = requests.exceptions.SSLError()

        manager = TokenManagerURL(
            token_api_url="https://example.com/token",
            token_api_key="test-key",
            token_api_minutes=30
        )

        with pytest.raises(ValueError, match="SSL verification failed for token API"):
            manager._fetch_new_token()

    @patch('src.gait.token.requests.post')
    def test_fetch_new_token_connection_error(
            self,
            mock_post,
    ):
        """Test token fetch handles connection errors."""
        mock_post.side_effect = requests.exceptions.ConnectionError()

        manager = TokenManagerURL(
            token_api_url="https://example.com/token",
            token_api_key="test-key",
            token_api_minutes=30
        )

        with pytest.raises(ValueError, match="Failed to connect to token API"):
            manager._fetch_new_token()

    @patch('src.gait.token.requests.post')
    def test_fetch_new_token_401_unauthorized(
            self,
            mock_post,
    ):
        """Test token fetch handles 401 authentication errors."""
        mock_response = Mock()
        mock_response.status_code = 401
        mock_response.raise_for_status.side_effect = requests.exceptions.HTTPError(response=mock_response)
        mock_post.return_value = mock_response

        manager = TokenManagerURL(
            token_api_url="https://example.com/token",
            token_api_key="test-key",
            token_api_minutes=30
        )

        with pytest.raises(ValueError, match="Authentication failed with token API"):
            manager._fetch_new_token()

    @patch('src.gait.token.requests.post')
    def test_fetch_new_token_403_forbidden(
            self,
            mock_post,
    ):
        """Test token fetch handles 403 forbidden errors."""
        mock_response = Mock()
        mock_response.status_code = 403
        mock_response.raise_for_status.side_effect = requests.exceptions.HTTPError(response=mock_response)
        mock_post.return_value = mock_response

        manager = TokenManagerURL(
            token_api_url="https://example.com/token",
            token_api_key="test-key",
            token_api_minutes=30
        )

        with pytest.raises(ValueError, match="Access forbidden to token API"):
            manager._fetch_new_token()

    @patch('src.gait.token.requests.post')
    def test_fetch_new_token_500_server_error(
            self,
            mock_post,
    ):
        """Test token fetch handles 500 server errors."""
        mock_response = Mock()
        mock_response.status_code = 500
        mock_response.raise_for_status.side_effect = requests.exceptions.HTTPError(response=mock_response)
        mock_post.return_value = mock_response

        manager = TokenManagerURL(
            token_api_url="https://example.com/token",
            token_api_key="test-key",
            token_api_minutes=30
        )

        with pytest.raises(ValueError, match="HTTP error 500 from token API"):
            manager._fetch_new_token()

    @patch('src.gait.token.requests.post')
    def test_fetch_new_token_invalid_json_response(
            self,
            mock_post,
    ):
        """Test token fetch handles invalid JSON response."""
        mock_response = Mock()
        mock_response.raise_for_status = Mock()
        mock_response.json.return_value = {"invalid": "response"}
        mock_post.return_value = mock_response

        manager = TokenManagerURL(
            token_api_url="https://example.com/token",
            token_api_key="test-key",
            token_api_minutes=30
        )

        with pytest.raises(ValueError, match="Missing required field 'token'"):
            manager._fetch_new_token()


class TestTokenManagerURLRetryLogic:
    @patch('src.gait.token.time.sleep')
    @patch('src.gait.token.requests.post')
    def test_retry_logic_is_ineffective_due_to_exception_conversion(
            self,
            mock_post,
            mock_sleep,
    ):
        """Test that retry logic is ineffective due to exception conversion.

        Note: The catch-all 'except Exception:' in _fetch_new_token converts
        ALL unhandled exceptions to ValueError, which prevents the retry logic
        from working since it only catches requests.exceptions.RequestException.
        This is a bug in the current implementation.
        """
        # Create a custom exception that would normally trigger retries
        class CustomRequestException(requests.exceptions.RequestException):
            pass

        mock_post.side_effect = CustomRequestException()

        manager = TokenManagerURL(
            token_api_url="https://example.com/token",
            token_api_key="test-key",
            token_api_minutes=30
        )

        # Should raise ValueError (converted from CustomRequestException)
        with pytest.raises(ValueError, match="Unexpected error during token fetch"):
            manager._fetch_new_token_with_retry()

        # Only one attempt because ValueError isn't caught by retry logic
        assert mock_post.call_count == 1
        assert mock_sleep.call_count == 0

    @patch('src.gait.token.time.sleep')
    @patch('src.gait.token.requests.post')
    def test_retry_logic_does_not_retry_on_value_error(
            self,
            mock_post,
            mock_sleep,
    ):
        """Test that retry logic doesn't retry on ValueError.

        Note: This demonstrates a potential bug - _fetch_new_token converts
        ConnectionError to ValueError, which prevents retries from working.
        """
        mock_post.side_effect = requests.exceptions.ConnectionError()

        manager = TokenManagerURL(
            token_api_url="https://example.com/token",
            token_api_key="test-key",
            token_api_minutes=30
        )

        # Should raise ValueError (not ConnectionError) and not retry
        with pytest.raises(ValueError, match="Failed to connect to token API"):
            manager._fetch_new_token_with_retry()

        # Only one attempt because ValueError isn't caught by retry logic
        assert mock_post.call_count == 1
        assert mock_sleep.call_count == 0

    def test_retry_logic_code_has_exponential_backoff(
            self,
    ):
        """Test that retry logic code contains exponential backoff logic.

        Note: While the retry logic code exists and would implement exponential
        backoff (1s, 2s, 4s...), it's currently ineffective due to exception
        conversion. This test documents the intended behavior for when the bug
        is fixed.
        """
        manager = TokenManagerURL(
            token_api_url="https://example.com/token",
            token_api_key="test-key",
            token_api_minutes=30
        )

        # Verify retry configuration
        assert manager._max_retries == 3
        assert manager._base_delay == 1

        # Expected delays would be: 1 * 2^0 = 1, 1 * 2^1 = 2, 1 * 2^2 = 4
        # This is the intended behavior when retries work properly


class TestTokenManagerURLCallMethod:
    @patch('src.gait.token.requests.post')
    def test_call_returns_some_with_valid_token(
            self,
            mock_post,
    ):
        """Test __call__ returns Some with valid token."""
        mock_response = Mock()
        mock_response.json.return_value = {
            "token": "valid-token",
            "exp": (datetime.now() + timedelta(hours=1)).timestamp()
        }
        mock_response.raise_for_status = Mock()
        mock_post.return_value = mock_response

        manager = TokenManagerURL(
            token_api_url="https://example.com/token",
            token_api_key="test-key",
            token_api_minutes=30
        )

        result = manager()

        assert isinstance(result, Some)
        assert result.get() == "valid-token"

    @patch('src.gait.token.requests.post')
    def test_call_returns_empty_on_error(
            self,
            mock_post,
    ):
        """Test __call__ returns Empty when token fetch fails."""
        mock_post.side_effect = requests.exceptions.ConnectionError()

        manager = TokenManagerURL(
            token_api_url="https://example.com/token",
            token_api_key="test-key",
            token_api_minutes=30
        )

        result = manager()

        assert isinstance(result, Empty)
        assert result.is_empty()

    @patch('src.gait.token.requests.post')
    def test_call_reuses_valid_token(
            self,
            mock_post,
    ):
        """Test __call__ reuses token when not expired."""
        mock_response = Mock()
        mock_response.json.return_value = {
            "token": "valid-token",
            "exp": (datetime.now() + timedelta(hours=1)).timestamp()
        }
        mock_response.raise_for_status = Mock()
        mock_post.return_value = mock_response

        manager = TokenManagerURL(
            token_api_url="https://example.com/token",
            token_api_key="test-key",
            token_api_minutes=30
        )

        # First call
        result1 = manager()
        assert isinstance(result1, Some)

        # Second call should reuse token
        result2 = manager()
        assert isinstance(result2, Some)
        assert result1.get() == result2.get()

        # Should only call API once
        assert mock_post.call_count == 1

    @patch('src.gait.token.requests.post')
    def test_call_refreshes_expired_token(
            self,
            mock_post,
    ):
        """Test __call__ refreshes token when expired."""
        # First token expires quickly
        mock_response1 = Mock()
        mock_response1.json.return_value = {
            "token": "first-token",
            "exp": (datetime.now() + timedelta(seconds=1)).timestamp()
        }
        mock_response1.raise_for_status = Mock()

        # Second token
        mock_response2 = Mock()
        mock_response2.json.return_value = {
            "token": "second-token",
            "exp": (datetime.now() + timedelta(hours=1)).timestamp()
        }
        mock_response2.raise_for_status = Mock()

        mock_post.side_effect = [mock_response1, mock_response2]

        manager = TokenManagerURL(
            token_api_url="https://example.com/token",
            token_api_key="test-key",
            token_api_minutes=0  # Token expires immediately
        )

        # First call
        result1 = manager()
        assert result1.get() == "first-token"

        # Wait for token to expire
        time.sleep(0.1)

        # Second call should fetch new token
        result2 = manager()
        assert result2.get() == "second-token"

        # Should call API twice
        assert mock_post.call_count == 2

    @patch('src.gait.token.requests.post')
    def test_call_thread_safety(
            self,
            mock_post,
    ):
        """Test __call__ is thread-safe with lock."""
        import threading

        mock_response = Mock()
        mock_response.json.return_value = {
            "token": "thread-safe-token",
            "exp": (datetime.now() + timedelta(hours=1)).timestamp()
        }
        mock_response.raise_for_status = Mock()
        mock_post.return_value = mock_response

        manager = TokenManagerURL(
            token_api_url="https://example.com/token",
            token_api_key="test-key",
            token_api_minutes=30
        )

        results = []

        def fetch_token():
            result = manager()
            results.append(result)

        # Create multiple threads
        threads = [threading.Thread(target=fetch_token) for _ in range(10)]

        # Start all threads
        for thread in threads:
            thread.start()

        # Wait for completion
        for thread in threads:
            thread.join()

        # All results should be Some with same token
        assert len(results) == 10
        assert all(isinstance(r, Some) for r in results)
        assert all(r.get() == "thread-safe-token" for r in results)

        # Should only fetch token once due to locking
        assert mock_post.call_count == 1
