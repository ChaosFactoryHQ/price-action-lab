"""Chart inputs independent of Streamlit, Plotly, and research algorithms."""

from dataclasses import dataclass
from datetime import date, datetime

from price_action_lab.data.aggregation import Candle, Timeframe, aggregate, session_windows
from price_action_lab.data.dataset import Dataset
from price_action_lab.data.models import utc
from price_action_lab.indicators.ema import ema


@dataclass(frozen=True)
class Annotation:
    """A marker supplied by a caller after its availability has been established."""

    close_time: datetime
    available_at: datetime
    price: float
    label: str

    def __post_init__(self) -> None:
        object.__setattr__(self, "close_time", utc(self.close_time))
        object.__setattr__(self, "available_at", utc(self.available_at))
        if self.available_at < self.close_time:
            raise ValueError("Annotation availability cannot precede the annotated bar close")


@dataclass(frozen=True)
class ChartPoint:
    candle: Candle
    ema20: float | None
    ema_available_at: datetime | None


@dataclass(frozen=True)
class ChartView:
    points: tuple[ChartPoint, ...]
    annotations: tuple[Annotation, ...]
    scheduled_closes: tuple[datetime, ...]


def chart_view(
    dataset: Dataset,
    timeframe: Timeframe,
    first_date: date,
    last_date: date,
    *,
    as_of: datetime,
    annotations: tuple[Annotation, ...] = (),
) -> ChartView:
    if first_date > last_date:
        raise ValueError("Date range must be ordered")
    timeframe = Timeframe(timeframe)
    cutoff = utc(as_of)
    bars = aggregate(dataset, timeframe, as_of=cutoff)
    averages = ema(candle.bar.close for candle in bars)
    points = []
    available = None
    for candle, average in zip(bars, averages):
        available = (
            max(available, candle.bar.available_at) if available else candle.bar.available_at
        )
        if first_date <= candle.trading_date <= last_date:
            points.append(ChartPoint(candle, average, available if average is not None else None))
    visible = {point.candle.bar.close_time for point in points}
    markers = tuple(
        mark for mark in annotations if mark.close_time in visible and mark.available_at <= cutoff
    )
    scheduled_closes = tuple(
        window[-1]
        for session in dataset.calendar.sessions
        if first_date <= session.trading_date <= last_date
        for window in session_windows(session, timeframe)
        if window[-1] <= cutoff
    )
    return ChartView(tuple(points), markers, scheduled_closes)
