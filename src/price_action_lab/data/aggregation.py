"""Session-aware aggregation with constituent availability checks."""

from collections.abc import Iterator
from dataclasses import dataclass
from datetime import date, datetime
from enum import Enum

from .dataset import Dataset
from .models import Bar, utc
from .sessions import Session


class Timeframe(str, Enum):
    M1 = "1m"
    M5 = "5m"
    M15 = "15m"
    M30 = "30m"
    M60 = "60m"
    DAILY = "1D"


@dataclass(frozen=True)
class Candle:
    trading_date: date
    bar: Bar


def session_windows(session: Session, timeframe: Timeframe) -> Iterator[tuple[datetime, ...]]:
    """Yield expected minute closes for each candle on the session grid."""
    if timeframe == Timeframe.DAILY:
        yield tuple(end for segment in session.segments for end in segment.minute_ends())
        return
    width = int(timeframe.value[:-1])
    for segment in session.segments:
        ends = segment.minute_ends()
        for i in range(0, len(ends), width):
            yield ends[i : i + width]


def aggregate(dataset: Dataset, timeframe: Timeframe, *, as_of: datetime) -> tuple[Candle, ...]:
    """Return only closed candles with every expected minute visible at the cutoff."""
    cutoff = utc(as_of)
    timeframe = Timeframe(timeframe)
    if dataset.provenance.adjustment != "unadjusted" and cutoff < dataset.provenance.retrieved_at:
        raise ValueError("Adjusted prices require a dataset vintage available at the cutoff")
    visible = {bar.close_time: bar for bar in dataset.bars if bar.available_at <= cutoff}
    result = []
    for session in dataset.calendar.sessions:
        for window in session_windows(session, timeframe):
            if not all(end in visible for end in window):
                continue
            bars = [visible[end] for end in window]
            result.append(
                Candle(
                    session.trading_date,
                    Bar(
                        bars[-1].close_time,
                        max(bar.available_at for bar in bars),
                        bars[0].open,
                        max(bar.high for bar in bars),
                        min(bar.low for bar in bars),
                        bars[-1].close,
                        sum(bar.volume for bar in bars),
                    ),
                )
            )
    return tuple(result)
