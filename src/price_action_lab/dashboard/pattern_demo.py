"""Purpose-built synthetic pattern scenarios on the normal Phase 1 minute grid."""

from dataclasses import dataclass
from datetime import date, time, timedelta
from decimal import Decimal

from price_action_lab.data.dataset import Dataset
from price_action_lab.data.models import MINUTE, Bar, Exchange, Instrument, Provenance
from price_action_lab.data.sessions import Calendar, Segment, Session, session_time
from price_action_lab.patterns.counting_models import Availability, Context, Qualification


@dataclass(frozen=True)
class PatternDemo:
    dataset: Dataset
    contexts: tuple[Context, ...]
    tick: Decimal = Decimal("0.25")


def _path(candle):
    """Generate 15 quarter-tick minute closes that preserve the given OHLC."""
    opening, high, low, close = candle
    knots = (opening, low, high, close) if close >= opening else (opening, high, low, close)
    return [
        round(start + (end - start) * i / 5)
        for start, end in zip(knots, knots[1:])
        for i in range(1, 6)
    ]


def _mirror(candle):
    opening, high, low, close = candle
    return 90 - opening, 90 - low, 90 - high, 90 - close


def pattern_demos() -> tuple[PatternDemo, ...]:
    exchange = Exchange("DEMO", "America/New_York")
    days = (date(2024, 4, 8), date(2024, 4, 9), date(2024, 4, 10))
    sessions = tuple(
        Session(
            day,
            (
                Segment(
                    session_time(day, time(9, 30), exchange),
                    session_time(day, time(14, 30), exchange),
                ),
            ),
        )
        for day in days
    )
    calendar = Calendar(
        exchange, "Fictional intraday pattern sessions", "1", days[0], days[-1], sessions
    )
    high = [
        (28, 34, 20, 24),
        (24, 37, 22, 33),
        (33, 40, 30, 38),
        (38, 43, 36, 41),
        (40, 41, 31, 34),
        (37, 42, 31, 33),
        (33, 39, 30, 33),
        (33, 41, 31, 37),
        (37, 38, 27, 31),
        (31, 40, 28, 36),
        (35, 37, 25, 29),
        (29, 39, 26, 35),
        (34, 36, 24, 29),
        (29, 38, 25, 34),
        (34, 43, 20, 31),
        (31, 35, 24, 27),
        (27, 37, 25, 34),
        (34, 39, 32, 35),
        (35, 40, 32, 37),
        (37, 41, 34, 40),
    ]
    low = [_mirror(candle) for candle in high]
    recovery = [
        (32, 36, 28, 33),
        (33, 39, 30, 36),
        None,
        (36, 38, 31, 32),
        (32, 41, 32, 39),
        (39, 42, 36, 40),
        (39, 40, 34, 36),
        (36, 43, 35, 42),
        (42, 45, 39, 43),
        (44, 47, 42, 46),
        (45, 46, 40, 43),
        (43, 46, 41, 45),
        (45, 48, 43, 47),
        (47, 50, 46, 48),
        (48, 49, 43, 44),
        (44, 47, 44, 46),
        (46, 49, 45, 48),
        (48, 51, 47, 49),
        (49, 50, 44, 45),
        (45, 49, 45, 48),
    ]

    def make(symbol, name, base, reflected):
        bars, contexts = [], []
        qualifications = (
            Qualification.BULL_PULLBACK,
            Qualification.BEAR_PULLBACK,
            Qualification.RANGE_BOTTOM,
        )
        if reflected:
            qualifications = (
                Qualification.BEAR_PULLBACK,
                Qualification.BULL_PULLBACK,
                Qualification.RANGE_TOP,
            )
        for day_index, (session, candles) in enumerate(zip(sessions, (high, low, recovery))):
            opens = session.segments[0].opens
            for i, candle in enumerate(candles):
                start = opens + timedelta(minutes=15 * i)
                if i in ((0, 15) if day_index != 2 else (0, 3, 9)):
                    identity = f"{symbol}-{day_index + 1}-{i + 1}"
                    qualification = qualifications[day_index] if i != 9 else None
                    contexts.append(
                        Context(
                            identity,
                            start,
                            start,
                            qualification,
                            identity if qualification else None,
                            "preconfigured synthetic correction"
                            if qualification
                            else "new leg declared",
                            Availability.ASSUMED,
                        )
                    )
                if candle is None:
                    continue
                if reflected:
                    candle = _mirror(candle)
                opening = candle[0]
                for minute, close in enumerate(_path(candle), 1):
                    end = start + minute * MINUTE
                    price = base + opening / 4
                    finish = base + close / 4
                    volume = 80 + ((minute * 29 + i * 47 + day_index * 13) % 220)
                    bars.append(
                        Bar(end, end, price, max(price, finish), min(price, finish), finish, volume)
                    )
                    opening = close
        root = Provenance(
            symbol,
            "1",
            "Price Action Lab",
            "Authored synthetic pattern sequence",
            sessions[-1].segments[-1].closes,
            "unadjusted",
            True,
        )
        return PatternDemo(
            Dataset(Instrument(symbol, name, "USD", exchange), root, calendar, tuple(bars)),
            tuple(contexts),
        )

    return (
        make("PATTERN-A", "Pattern workshop", 4180, False),
        make("PATTERN-B", "Pattern workshop mirror", 184, True),
    )
