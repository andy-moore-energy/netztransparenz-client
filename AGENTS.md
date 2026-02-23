# AGENTS.md — netztransparenz-client

Agent-neutral project memory for AI coding assistants working on this repository.

## Purpose

Standalone Python package that wraps the [Netztransparenz.de REST API](https://www.netztransparenz.de/en/Web-API).
Provides OAuth 2.0 authentication and typed access to German TSO transparency data
(activated aFRR volumes, CBMP prices, imbalance data).

Consumed by `bess-today` as an external dependency.

## Key Commands

```bash
# Install (dev)
poetry install

# Lint + format
poetry run ruff check src tests
poetry run ruff format src tests

# Type check
poetry run mypy src

# Run tests (unit only, no live credentials needed)
poetry run pytest

# Run live integration tests (requires NTZ credentials in env)
NTZ_CLIENT_ID=... NTZ_CLIENT_SECRET=... poetry run pytest --live
```

## Project Layout

```
src/netztransparenz_client/
    __init__.py        # Public API: NTZAuth, NTZClient, NTZAuthError, NTZClientError
    auth.py            # NTZAuth — OAuth 2.0 client_credentials token management
    client.py          # NTZClient — API calls, CSV parsing
    exceptions.py      # NTZAuthError, NTZClientError
    models.py          # Pydantic response models (ActivatedAFRRVolume, …)

tests/
    conftest.py        # --live flag, skip logic
    test_auth.py       # NTZAuth unit tests (mocked with `responses`)
    fixtures/          # Shared CSV fixtures for client tests
```

## API Notes

### Authentication
- Token URL: `https://identity.netztransparenz.de/users/connect/token`
- Grant type: `client_credentials`
- Token lifetime: 3600 s; `NTZAuth` refreshes 60 s before expiry
- Register credentials at https://www.netztransparenz.de/en/Web-API

### aFRR Activated Volumes endpoint
```
GET {API_BASE}/data/AktivierteSRL/SRL/{quality}/{date_from}/{date_to}
```
- `quality`: `Qualitaetsgesichert` (preferred) → `Betrieblich` (fallback)
- `date_from` / `date_to`: `YYYY-MM-DD`
- Response: CSV with semicolon separator, comma as decimal separator, German date `DD.MM.YYYY`

### CSV quirks
- Separator: `;`
- Decimal separator: `,` (not `.`)
- Date format: `DD.MM.YYYY HH:MM`
- Encoding: UTF-8 with possible BOM
- Always pass `decimal=","` and `sep=";"` to `pd.read_csv`

## Code Style

- Line length: 100 characters
- Quotes: double
- mypy strict — all functions must have type annotations
- Use `|` union syntax (Python 3.10+), not `Optional[X]` or `Union[X, Y]`
- Avoid writing comments unless absolutely necessary — prefer self-documenting code
- Docstrings on public API methods only; not on trivial helpers
- All public symbols in `__all__` in `__init__.py`

## Testing

- Use `responses` library for HTTP mocking (not `unittest.mock` for HTTP calls)
- Mark live API tests with `@pytest.mark.live` — CI skips them; run locally with `--live`
- Unit tests must not make real network calls or read from env vars
- Fixture CSV files go in `tests/fixtures/` for realistic parse tests

## Version Management

Version is defined once in `pyproject.toml` (`version = "0.1.0"`).
To release a new version:
1. Update `version` in `pyproject.toml`
2. Update `CHANGELOG.md`
3. Commit and tag: `git tag vX.Y.Z && git push --tags`
4. CI publishes to PyPI automatically via Trusted Publishing on tag push.
