"""OAuth 2.0 authentication for the Netztransparenz.de API."""

import logging
from datetime import UTC, datetime, timedelta

import requests

from netztransparenz_client.exceptions import NTZAuthError

logger = logging.getLogger(__name__)

_TOKEN_URL = "https://identity.netztransparenz.de/users/connect/token"
_REFRESH_BUFFER_SECONDS = 60


class NTZAuth:
    """OAuth 2.0 client-credentials authenticator for Netztransparenz.de.

    Obtains a Bearer token from the identity server and caches it for reuse.
    A new token is fetched automatically when the cached one is within 60 seconds
    of expiry (tokens have a 3600 s lifetime by default).

    Args:
        client_id: OAuth 2.0 client ID from your Netztransparenz.de registration.
        client_secret: Corresponding client secret.

    Raises:
        NTZAuthError: On construction if credentials are empty strings.

    Example::

        auth = NTZAuth(client_id="my-id", client_secret="my-secret")
        token = auth.get_token()   # "eyJ..."
        headers = {"Authorization": f"Bearer {token}"}
    """

    def __init__(self, client_id: str, client_secret: str) -> None:
        if not client_id or not client_secret:
            raise NTZAuthError(
                "client_id and client_secret must be non-empty strings. "
                "Register at https://www.netztransparenz.de/en/Web-API"
            )
        self._client_id = client_id
        self._client_secret = client_secret
        self._token: str | None = None
        self._token_expires_at: datetime | None = None

    def get_token(self) -> str:
        """Return a valid Bearer token, fetching a new one if necessary.

        Returns:
            Access token string (without the "Bearer " prefix).

        Raises:
            NTZAuthError: If the token endpoint returns an error or is unreachable.
        """
        now = datetime.now(UTC)

        if (
            self._token is not None
            and self._token_expires_at is not None
            and now < self._token_expires_at
        ):
            logger.debug("ntz_auth_cache_hit")
            return self._token

        token, expires_in = self._fetch_token()
        self._token = token
        self._token_expires_at = now + timedelta(seconds=expires_in - _REFRESH_BUFFER_SECONDS)
        logger.debug("ntz_auth_token_refreshed", extra={"expires_in": expires_in})
        return self._token

    def _fetch_token(self) -> tuple[str, int]:
        """POST to the token endpoint and return (access_token, expires_in).

        Raises:
            NTZAuthError: On any HTTP or JSON error.
        """
        try:
            resp = requests.post(
                _TOKEN_URL,
                data={
                    "grant_type": "client_credentials",
                    "client_id": self._client_id,
                    "client_secret": self._client_secret,
                },
                timeout=30,
            )
            resp.raise_for_status()
        except requests.HTTPError as exc:
            raise NTZAuthError(
                f"Token endpoint returned {exc.response.status_code}: {exc.response.text[:200]}"
            ) from exc
        except requests.RequestException as exc:
            raise NTZAuthError(f"Token request failed: {exc}") from exc

        try:
            data = resp.json()
            access_token: str = data["access_token"]
            expires_in: int = int(data.get("expires_in", 3600))
        except (KeyError, ValueError, TypeError) as exc:
            raise NTZAuthError(f"Unexpected token response format: {exc}") from exc

        return access_token, expires_in
