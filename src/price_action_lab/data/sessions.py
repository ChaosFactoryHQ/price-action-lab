"""Explicit, versioned exchange schedules with minute-aligned trading segments."""

from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from .models import MINUTE, Exchange, utc


def session_time(day: date, local_time: time, exchange: Exchange) -> datetime:
    """Convert an unambiguous exchange wall time to UTC."""
    zone = ZoneInfo(exchange.timezone)
    wall = datetime.combine(day, local_time)
    if wall.tzinfo is not None:
        raise ValueError("Expected an unqualified exchange wall time")
    candidates = {
        value
        for fold in (0, 1)
        if (value := utc(wall.replace(tzinfo=zone, fold=fold)))
        .astimezone(zone)
        .replace(tzinfo=None)
        == wall
    }
    if len(candidates) != 1:
        raise ValueError("Ambiguous or nonexistent wall time; supply an explicit UTC instant")
    return candidates.pop()


@dataclass(frozen=True)
class Segment:
    opens: datetime
    closes: datetime

    def __post_init__(self) -> None:
        for field in ("opens", "closes"):
            value = utc(getattr(self, field))
            if value.second or value.microsecond:
                raise ValueError("Segment boundaries must align to UTC minutes")
            object.__setattr__(self, field, value)
        if self.opens >= self.closes:
            raise ValueError("Segment close must follow open")

    def minute_ends(self) -> tuple[datetime, ...]:
        return tuple(self.opens + MINUTE * i for i in range(1, self.minutes + 1))

    @property
    def minutes(self) -> int:
        return (self.closes - self.opens) // MINUTE


@dataclass(frozen=True)
class Session:
    trading_date: date
    segments: tuple[Segment, ...]

    def __post_init__(self) -> None:
        object.__setattr__(self, "segments", tuple(self.segments))
        if not self.segments:
            raise ValueError("An open session requires at least one segment")
        if any(a.closes > b.opens for a, b in zip(self.segments, self.segments[1:])):
            raise ValueError("Session segments must be ordered and cannot overlap")


@dataclass(frozen=True)
class Calendar:
    """A complete schedule for an inclusive range of exchange trading dates."""

    exchange: Exchange
    source: str
    version: str
    first_date: date
    last_date: date
    sessions: tuple[Session, ...]

    def __post_init__(self) -> None:
        object.__setattr__(self, "sessions", tuple(self.sessions))
        if self.first_date > self.last_date or not self.source.strip() or not self.version.strip():
            raise ValueError("A calendar requires valid coverage, source and version")
        zone = ZoneInfo(self.exchange.timezone)
        for session in self.sessions:
            if not self.first_date <= session.trading_date <= self.last_date:
                raise ValueError("Session outside calendar coverage")
            if session.segments[-1].closes.astimezone(zone).date() != session.trading_date:
                raise ValueError("Trading date must be the exchange-local final close date")
        for previous, current in zip(self.sessions, self.sessions[1:]):
            if (
                previous.trading_date >= current.trading_date
                or previous.segments[-1].closes > current.segments[0].opens
            ):
                raise ValueError("Sessions must be ordered and cannot overlap")

    @property
    def closed_dates(self) -> tuple[date, ...]:
        open_dates = {session.trading_date for session in self.sessions}
        return tuple(
            day
            for i in range((self.last_date - self.first_date).days + 1)
            if (day := self.first_date + timedelta(days=i)) not in open_dates
        )
