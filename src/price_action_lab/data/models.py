"""Canonical historical bar and provenance records."""

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from math import isfinite
from typing import Literal
from zoneinfo import ZoneInfo

MINUTE = timedelta(minutes=1)
Adjustment = Literal["unadjusted", "split_adjusted", "total_return_adjusted"]


def utc(value: datetime) -> datetime:
    if not isinstance(value, datetime) or value.utcoffset() is None:
        raise ValueError("Timestamp must have an explicit UTC offset")
    return value.astimezone(timezone.utc)


@dataclass(frozen=True)
class Exchange:
    code: str
    timezone: str

    def __post_init__(self) -> None:
        if not self.code.strip():
            raise ValueError("Exchange code is required")
        ZoneInfo(self.timezone)


@dataclass(frozen=True)
class Instrument:
    symbol: str
    name: str
    currency: str
    exchange: Exchange

    def __post_init__(self) -> None:
        if not all(field.strip() for field in (self.symbol, self.name, self.currency)):
            raise ValueError("Instrument symbol, name and currency are required")


@dataclass(frozen=True)
class Provenance:
    dataset_id: str
    version: str
    provider: str
    source: str
    retrieved_at: datetime
    adjustment: Adjustment
    synthetic: bool
    adjustment_notes: str = ""

    def __post_init__(self) -> None:
        for field in (self.dataset_id, self.version, self.provider, self.source):
            if not field.strip():
                raise ValueError("Dataset ID, version, provider and source are required")
        if not isinstance(self.synthetic, bool):
            raise ValueError("Synthetic status must be a boolean")
        if self.adjustment not in ("unadjusted", "split_adjusted", "total_return_adjusted"):
            raise ValueError("Unknown price adjustment policy")
        if self.adjustment != "unadjusted" and not self.adjustment_notes.strip():
            raise ValueError("Adjusted prices require documented adjustment and vintage rules")
        object.__setattr__(self, "retrieved_at", utc(self.retrieved_at))

    @property
    def key(self) -> tuple[str, str]:
        return self.dataset_id, self.version


@dataclass(frozen=True)
class Bar:
    """One finalized observation with separate event and knowledge times."""

    close_time: datetime
    available_at: datetime
    open: float
    high: float
    low: float
    close: float
    volume: int

    def __post_init__(self) -> None:
        object.__setattr__(self, "close_time", utc(self.close_time))
        object.__setattr__(self, "available_at", utc(self.available_at))
        if self.available_at < self.close_time:
            raise ValueError("Availability cannot precede close")
        prices = (self.open, self.high, self.low, self.close)
        if any(
            isinstance(price, bool) or not isinstance(price, (int, float)) or not isfinite(price)
            for price in prices
        ):
            raise ValueError("Prices must be finite numbers")
        if (
            min(prices) <= 0
            or not self.low <= min(self.open, self.close) <= max(self.open, self.close) <= self.high
        ):
            raise ValueError("Prices must be positive with consistent OHLC bounds")
        if type(self.volume) is not int or self.volume < 0:
            raise ValueError("Volume must be a nonnegative integer")
