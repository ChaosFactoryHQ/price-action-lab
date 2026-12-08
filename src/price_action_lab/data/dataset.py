"""Validated one-minute datasets and provider interface."""

from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Protocol

from .models import Bar, Instrument, Provenance, utc
from .sessions import Calendar


@dataclass(frozen=True)
class Coverage:
    missing_minutes: tuple[datetime, ...]
    scheduled_closures: tuple[date, ...]


@dataclass(frozen=True)
class Dataset:
    instrument: Instrument
    provenance: Provenance
    calendar: Calendar
    bars: tuple[Bar, ...]
    coverage: Coverage = field(init=False)

    def __post_init__(self) -> None:
        bars = tuple(self.bars)
        if self.instrument.exchange != self.calendar.exchange:
            raise ValueError("Instrument and calendar exchanges differ")
        expected = {
            instant
            for session in self.calendar.sessions
            for segment in session.segments
            for instant in segment.minute_ends()
        }
        found = set()
        for bar in bars:
            if bar.close_time in found:
                raise ValueError(f"Duplicate bar close: {bar.close_time.isoformat()}")
            if bar.close_time not in expected:
                raise ValueError(f"Bar outside scheduled minute grid: {bar.close_time.isoformat()}")
            if bar.available_at > self.provenance.retrieved_at:
                raise ValueError("Bar availability follows dataset retrieval")
            found.add(bar.close_time)
        object.__setattr__(self, "bars", tuple(sorted(bars, key=lambda bar: bar.close_time)))
        object.__setattr__(
            self, "coverage", Coverage(tuple(sorted(expected - found)), self.calendar.closed_dates)
        )

    def require_research_snapshot(self, as_of: datetime) -> None:
        """Require a point-in-time dataset vintage suitable for research at the cutoff."""
        if self.provenance.synthetic:
            raise ValueError("Synthetic datasets are for tests and demonstrations")
        if self.provenance.adjustment != "unadjusted" and utc(as_of) < self.provenance.retrieved_at:
            raise ValueError("Adjusted prices require a dataset vintage available at the cutoff")


class HistoricalProvider(Protocol):
    """Return one normalized versioned snapshot for an explicit schedule."""

    def load(
        self, instrument: Instrument, calendar: Calendar, provenance: Provenance
    ) -> Dataset: ...
