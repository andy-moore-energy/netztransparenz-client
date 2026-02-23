"""Public exceptions for netztransparenz-client."""


class NTZAuthError(Exception):
    """Raised when OAuth 2.0 authentication fails.

    Covers: missing credentials, network errors reaching the token endpoint,
    non-2xx HTTP responses, and malformed token responses.
    """


class NTZClientError(Exception):
    """Raised when an API data request fails.

    Covers: non-2xx HTTP responses from data endpoints, CSV parse errors,
    and unsupported parameter combinations.
    """
