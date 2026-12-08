"""Deterministic fictional datasets for dashboard demonstrations."""

from datetime import date, time, timedelta
from math import sin

from .dataset import Dataset
from .models import Bar, Exchange, Instrument, Provenance
from .sessions import Calendar, Segment, Session, session_time


def demo_datasets() -> tuple[Dataset, ...]:
    exchange = Exchange("DEMO", "America/New_York")
    start = date(2024, 3, 1)
    end = date(2024, 4, 12)
    holidays = {date(2024, 3, 29)}
    sessions = []
    for offset in range((end - start).days + 1):
        day = start + timedelta(days=offset)
        if day.weekday() >= 5 or day in holidays:
            continue
        opens = session_time(day, time(9, 30), exchange)
        closes = session_time(day, time(13 if day == end else 16), exchange)
        sessions.append(Session(day, (Segment(opens, closes),)))
    calendar = Calendar(exchange, "Fictional demonstration calendar", "1", start, end, sessions)
    retrieved_at = sessions[-1].segments[-1].closes + timedelta(seconds=2)
    datasets = []
    for symbol, name, base, phase in (
        ("DEMO-A", "Demonstration A", 100, 0),
        ("DEMO-B", "Demonstration B", 154, 2),
    ):
        bars = []
        previous = base
        for index, instant in enumerate(
            end
            for session in sessions
            for segment in session.segments
            for end in segment.minute_ends()
        ):
            close = round(
                base
                + index * 0.00035
                + 2 * sin(index / 180 + phase)
                + 1.1 * sin(index / 57 + phase)
                + 0.2 * sin(index / 5),
                4,
            )
            bars.append(
                Bar(
                    instant,
                    instant + timedelta(seconds=2),
                    previous,
                    round(max(previous, close) + 0.04, 4),
                    round(min(previous, close) - 0.04, 4),
                    close,
                    70 + (index * 37 + phase) % 235,
                )
            )
            previous = close
        datasets.append(
            Dataset(
                Instrument(symbol, name, "USD", exchange),
                Provenance(
                    symbol,
                    "1",
                    "Price Action Lab",
                    "Deterministic fictional data",
                    retrieved_at,
                    "unadjusted",
                    True,
                ),
                calendar,
                tuple(bars),
            )
        )
    return tuple(datasets)
