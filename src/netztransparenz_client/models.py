"""Pydantic v2 response models for Netztransparenz.de API data."""

from datetime import datetime

from pydantic import BaseModel, Field


class ActivatedAFRRVolume(BaseModel):
    """One 15-minute interval of activated aFRR volume for Germany.

    Source: ``/api/v1/data/AktivierteSRL/...`` endpoint.
    """

    timestamp: datetime = Field(description="Start of the 15-min interval (UTC)")
    activated_up_mw: float = Field(description="Upward activated aFRR volume (MW, ≥0)")
    activated_down_mw: float = Field(description="Downward activated aFRR volume (MW, ≥0)")
