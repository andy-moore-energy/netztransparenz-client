"""NTZClient — high-level endpoint methods for Netztransparenz.de."""

import logging
from datetime import datetime

from netztransparenz_client.auth import NTZAuth
from netztransparenz_client.exceptions import NTZClientError
from netztransparenz_client.models import ActivatedAFRRVolume

logger = logging.getLogger(__name__)

_API_BASE = "https://ds.netztransparenz.de/api/v1"


class NTZClient:
    """High-level client for Netztransparenz.de data endpoints.

    Handles authentication automatically via :class:`NTZAuth`.

    Args:
        client_id: OAuth 2.0 client ID.
        client_secret: Corresponding client secret.

    Example::

        client = NTZClient(client_id="...", client_secret="...")
        volumes = client.fetch_afrr_activated_volumes(
            start=datetime(2026, 1, 1, tzinfo=timezone.utc),
            end=datetime(2026, 1, 2, tzinfo=timezone.utc),
        )
    """

    def __init__(self, client_id: str, client_secret: str) -> None:
        self._auth = NTZAuth(client_id=client_id, client_secret=client_secret)

    def fetch_afrr_activated_volumes(
        self,
        start: datetime,
        end: datetime,
    ) -> list[ActivatedAFRRVolume]:
        """Fetch activated aFRR volumes (AktivierteSRL) for Germany.

        Tries the quality-assured (``Qualitaetsgesichert``) tier first; falls back
        to operational (``Betrieblich``) for data not yet quality-assured (approx.
        last 30 days).

        Args:
            start: Start of the requested window (timezone-aware).
            end: End of the requested window (timezone-aware, exclusive).

        Returns:
            List of :class:`ActivatedAFRRVolume` records, one per 15-min interval.

        Raises:
            NTZClientError: On HTTP errors or CSV parse failures.
        """
        import requests

        date_from = start.strftime("%Y-%m-%dT%H:%M:%SZ")
        date_to = end.strftime("%Y-%m-%dT%H:%M:%SZ")

        for quality in ("Qualitaetsgesichert", "Betrieblich"):
            url = f"{_API_BASE}/data/AktivierteSRL/SRL/{quality}/{date_from}/{date_to}"
            try:
                resp = requests.get(
                    url,
                    headers={"Authorization": f"Bearer {self._auth.get_token()}"},
                    timeout=60,
                )
                if resp.status_code == 404:
                    continue
                resp.raise_for_status()
            except requests.HTTPError as exc:
                raise NTZClientError(
                    f"API request failed ({exc.response.status_code}): {exc.response.text[:200]}"
                ) from exc
            except requests.RequestException as exc:
                raise NTZClientError(f"Request failed: {exc}") from exc

            return self._parse_afrr_csv(resp.text)

        return []

    def _parse_afrr_csv(self, csv_text: str) -> list[ActivatedAFRRVolume]:
        """Parse the semicolon-delimited CSV returned by the AktivierteSRL endpoint.

        CSV format:
        - Separator: ``;``
        - Decimal: ``,`` (European)
        - Date column: ``Datum`` (``DD.MM.YYYY``)
        - Start-time column: ``von`` (``HH:MM``)
        - Up-volume column: ``Betrag [MW]`` for direction ``Hoch`` (positive)
        - Down-volume column: ``Betrag [MW]`` for direction ``Runter`` (positive)

        Raises:
            NTZClientError: If mandatory columns are missing or data cannot be parsed.
        """
        import io
        from datetime import UTC, timedelta

        import csv

        reader = csv.DictReader(io.StringIO(csv_text), delimiter=";")

        # Aggregate up/down volumes per timestamp
        volumes: dict[datetime, dict[str, float]] = {}

        try:
            for row in reader:
                date_str = row.get("Datum", "").strip()
                time_str = row.get("von", "").strip()
                direction = row.get("Richtung", "").strip()
                amount_str = row.get("Betrag [MW]", "0").strip().replace(",", ".")

                if not date_str or not time_str:
                    continue

                day, month, year = date_str.split(".")
                hour, minute = time_str.split(":")
                ts = datetime(
                    int(year), int(month), int(day),
                    int(hour), int(minute),
                    tzinfo=UTC,
                )

                amount = float(amount_str) if amount_str else 0.0
                entry = volumes.setdefault(ts, {"up": 0.0, "down": 0.0})

                if direction.lower() in ("hoch", "up", "+"):
                    entry["up"] += amount
                elif direction.lower() in ("runter", "down", "-"):
                    entry["down"] += amount

        except (ValueError, KeyError) as exc:
            raise NTZClientError(f"Failed to parse aFRR CSV: {exc}") from exc

        return [
            ActivatedAFRRVolume(
                timestamp=ts,
                activated_up_mw=v["up"],
                activated_down_mw=v["down"],
            )
            for ts, v in sorted(volumes.items())
        ]
