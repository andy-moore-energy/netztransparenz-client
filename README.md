# netztransparenz-client

Python client for the [Netztransparenz.de REST API](https://www.netztransparenz.de/en/Web-API).

Provides OAuth 2.0 authentication and typed access to German TSO transparency data:
activated aFRR volumes, CBMP prices, and imbalance data.

## Installation

```bash
pip install netztransparenz-client
```

## Quickstart

```python
from netztransparenz_client import NTZAuth, NTZClient
from datetime import date

client = NTZClient(client_id="your-id", client_secret="your-secret")

volumes = client.fetch_afrr_activated_volumes(
    start=date(2025, 1, 1),
    end=date(2025, 1, 7),
)
for v in volumes:
    print(v.timestamp, v.activated_up_mw, v.activated_down_mw)
```

## Credentials

Register at https://www.netztransparenz.de/en/Web-API to obtain a `client_id` and `client_secret`.

Store them in environment variables and load with `python-dotenv` or similar:

```bash
export NTZ_CLIENT_ID=your-client-id
export NTZ_CLIENT_SECRET=your-client-secret
```

## Development

```bash
poetry install
poetry run pytest
poetry run ruff check src tests
poetry run mypy src
```

Run live integration tests (requires credentials):

```bash
NTZ_CLIENT_ID=... NTZ_CLIENT_SECRET=... poetry run pytest --live
```

## License

MIT
