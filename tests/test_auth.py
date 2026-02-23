"""Unit tests for NTZAuth."""

from datetime import UTC, datetime, timedelta

import pytest
import responses as rsps_lib

from netztransparenz_client.auth import NTZAuth, _TOKEN_URL
from netztransparenz_client.exceptions import NTZAuthError

_FAKE_TOKEN = "eyJfake.token.value"
_TOKEN_RESPONSE = {"access_token": _FAKE_TOKEN, "expires_in": 3600, "token_type": "Bearer"}


class TestNTZAuthConstruction:
    """Test NTZAuth constructor validation."""

    def test_empty_client_id_raises(self) -> None:
        with pytest.raises(NTZAuthError, match="non-empty"):
            NTZAuth(client_id="", client_secret="secret")

    def test_empty_client_secret_raises(self) -> None:
        with pytest.raises(NTZAuthError, match="non-empty"):
            NTZAuth(client_id="my-id", client_secret="")

    def test_valid_credentials_ok(self) -> None:
        auth = NTZAuth(client_id="my-id", client_secret="my-secret")
        assert auth._token is None
        assert auth._token_expires_at is None


class TestGetTokenHappyPath:
    """Test successful token fetch and caching."""

    @rsps_lib.activate
    def test_first_call_fetches_token(self) -> None:
        rsps_lib.add(rsps_lib.POST, _TOKEN_URL, json=_TOKEN_RESPONSE, status=200)

        auth = NTZAuth(client_id="id", client_secret="secret")
        token = auth.get_token()

        assert token == _FAKE_TOKEN
        assert len(rsps_lib.calls) == 1

    @rsps_lib.activate
    def test_second_call_uses_cache(self) -> None:
        rsps_lib.add(rsps_lib.POST, _TOKEN_URL, json=_TOKEN_RESPONSE, status=200)

        auth = NTZAuth(client_id="id", client_secret="secret")
        auth.get_token()
        auth.get_token()  # should hit cache

        assert len(rsps_lib.calls) == 1  # only one HTTP call

    @rsps_lib.activate
    def test_expired_token_triggers_refresh(self) -> None:
        rsps_lib.add(rsps_lib.POST, _TOKEN_URL, json=_TOKEN_RESPONSE, status=200)
        rsps_lib.add(rsps_lib.POST, _TOKEN_URL, json={**_TOKEN_RESPONSE, "access_token": "new-token"}, status=200)

        auth = NTZAuth(client_id="id", client_secret="secret")
        # Manually plant an expired token
        auth._token = "old-token"
        auth._token_expires_at = datetime.now(UTC) - timedelta(seconds=1)

        token = auth.get_token()

        assert token == "new-token"
        assert len(rsps_lib.calls) == 1  # refresh fetched exactly once

    @rsps_lib.activate
    def test_token_within_refresh_buffer_triggers_refresh(self) -> None:
        """Token expiring in <60 s should be refreshed proactively."""
        rsps_lib.add(rsps_lib.POST, _TOKEN_URL, json=_TOKEN_RESPONSE, status=200)

        auth = NTZAuth(client_id="id", client_secret="secret")
        # Token expires in 30 s — inside the 60 s buffer
        auth._token = "almost-expired"
        auth._token_expires_at = datetime.now(UTC) + timedelta(seconds=30)

        token = auth.get_token()

        assert token == _FAKE_TOKEN
        assert len(rsps_lib.calls) == 1

    @rsps_lib.activate
    def test_request_sends_correct_form_data(self) -> None:
        rsps_lib.add(rsps_lib.POST, _TOKEN_URL, json=_TOKEN_RESPONSE, status=200)

        auth = NTZAuth(client_id="my-client-id", client_secret="my-client-secret")
        auth.get_token()

        call = rsps_lib.calls[0]
        body = dict(pair.split("=") for pair in call.request.body.split("&"))
        assert body["grant_type"] == "client_credentials"
        assert body["client_id"] == "my-client-id"
        assert body["client_secret"] == "my-client-secret"


class TestGetTokenErrors:
    """Test error handling in NTZAuth."""

    @rsps_lib.activate
    def test_http_401_raises_auth_error(self) -> None:
        rsps_lib.add(rsps_lib.POST, _TOKEN_URL, json={"error": "unauthorized"}, status=401)

        auth = NTZAuth(client_id="id", client_secret="bad-secret")
        with pytest.raises(NTZAuthError, match="401"):
            auth.get_token()

    @rsps_lib.activate
    def test_http_500_raises_auth_error(self) -> None:
        rsps_lib.add(rsps_lib.POST, _TOKEN_URL, body="Internal Server Error", status=500)

        auth = NTZAuth(client_id="id", client_secret="secret")
        with pytest.raises(NTZAuthError, match="500"):
            auth.get_token()

    @rsps_lib.activate
    def test_connection_error_raises_auth_error(self) -> None:
        rsps_lib.add(rsps_lib.POST, _TOKEN_URL, body=ConnectionError("network failure"))

        auth = NTZAuth(client_id="id", client_secret="secret")
        with pytest.raises(NTZAuthError, match="Token request failed"):
            auth.get_token()

    @rsps_lib.activate
    def test_missing_access_token_field_raises_auth_error(self) -> None:
        rsps_lib.add(rsps_lib.POST, _TOKEN_URL, json={"token_type": "Bearer"}, status=200)

        auth = NTZAuth(client_id="id", client_secret="secret")
        with pytest.raises(NTZAuthError, match="Unexpected token response format"):
            auth.get_token()

    @rsps_lib.activate
    def test_malformed_json_raises_auth_error(self) -> None:
        rsps_lib.add(rsps_lib.POST, _TOKEN_URL, body="not-json", status=200)

        auth = NTZAuth(client_id="id", client_secret="secret")
        with pytest.raises(NTZAuthError):
            auth.get_token()
