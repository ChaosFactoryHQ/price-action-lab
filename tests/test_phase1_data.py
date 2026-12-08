import csv
import json
from dataclasses import replace
from datetime import date, datetime, time, timedelta, timezone

import pytest

from price_action_lab.data.aggregation import Timeframe, aggregate
from price_action_lab.data.dataset import Dataset
from price_action_lab.data.demo import demo_datasets
from price_action_lab.data.ingestion import COLUMNS, FileProvider
from price_action_lab.data.models import MINUTE, Bar, Exchange, Instrument, Provenance
from price_action_lab.data.sessions import Calendar, Segment, Session, session_time
from price_action_lab.data.storage import LocalStore

UTC = timezone.utc
FRIDAY = date(2024, 3, 8)
MONDAY = date(2024, 3, 11)
TUESDAY = date(2024, 3, 12)


@pytest.fixture
def dataset():
    exchange = Exchange("TEST", "America/New_York")

    def segment(day, opens, length):
        start = session_time(day, opens, exchange)
        return Segment(start, start + length * MINUTE)

    sessions = (
        Session(FRIDAY, (segment(FRIDAY, time(9, 30), 65),)),
        Session(MONDAY, (segment(MONDAY, time(9, 30), 7), segment(MONDAY, time(12), 5))),
    )
    calendar = Calendar(exchange, "Synthetic schedule", "1", FRIDAY, TUESDAY, sessions)
    ends = [end for session in sessions for item in session.segments for end in item.minute_ends()]
    bars = tuple(
        Bar(end, end + timedelta(seconds=2), 100 + i, 103 + i, 99 + i, 102 + i, i)
        for i, end in enumerate(ends)
    )
    return Dataset(
        Instrument("TEST", "Fictional", "USD", exchange),
        Provenance("test", "1", "fixture", "synthetic", ends[-1] + MINUTE, "unadjusted", True),
        calendar,
        bars,
    )


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("low", 0),
        ("high", 1),
        ("close", float("inf")),
        ("open", float("nan")),
        ("open", True),
        ("volume", -1),
        ("volume", 1.25),
        ("volume", True),
        ("available_at", datetime(2020, 1, 1, tzinfo=UTC)),
        ("close_time", datetime(2024, 3, 8, 14, 31)),
    ],
)
def test_invalid_bars(dataset, field, value):
    with pytest.raises(ValueError):
        replace(dataset.bars[0], **{field: value})


def test_duplicate_off_grid_late_and_missing(dataset):
    original = dataset.bars[0]
    with pytest.raises(ValueError, match="Duplicate"):
        replace(dataset, bars=(original, original))
    with pytest.raises(ValueError, match="scheduled minute"):
        replace(dataset, bars=(replace(original, close_time=original.close_time - MINUTE),))
    with pytest.raises(ValueError, match="retrieval"):
        replace(
            dataset,
            bars=(replace(original, available_at=dataset.provenance.retrieved_at + MINUTE),),
        )
    missing = replace(dataset, bars=tuple(reversed(dataset.bars[1:])))
    assert missing.bars == dataset.bars[1:]
    assert missing.coverage.missing_minutes == (original.close_time,)
    assert missing.coverage.scheduled_closures == (date(2024, 3, 9), date(2024, 3, 10), TUESDAY)


def test_dst_conversion_and_ambiguous_times(dataset):
    exchange = dataset.instrument.exchange
    first, second = dataset.calendar.sessions
    assert first.segments[0].opens == datetime(2024, 3, 8, 14, 30, tzinfo=UTC)
    assert second.segments[0].opens == datetime(2024, 3, 11, 13, 30, tzinfo=UTC)
    for day, wall in ((date(2024, 3, 10), time(2, 30)), (date(2024, 11, 3), time(1, 30))):
        with pytest.raises(ValueError, match="Ambiguous or nonexistent"):
            session_time(day, wall, exchange)
    original = dataset.bars[0]
    offset = timezone(timedelta(hours=-5))
    assert replace(original, close_time=original.close_time.astimezone(offset)) == original


def test_overnight_session_keeps_its_exchange_trading_date(dataset):
    start = datetime(2024, 3, 11, 3, 58, tzinfo=UTC)
    session = Session(MONDAY, (Segment(start, start + 4 * MINUTE),))
    calendar = replace(dataset.calendar, sessions=(session,))
    bars = tuple(
        replace(dataset.bars[0], close_time=end, available_at=end)
        for end in session.segments[0].minute_ends()
    )
    overnight = replace(dataset, calendar=calendar, bars=bars)
    (candle,) = aggregate(overnight, Timeframe.DAILY, as_of=bars[-1].available_at)
    assert candle.trading_date == MONDAY
    assert candle.bar.close_time == datetime(2024, 3, 11, 4, 2, tzinfo=UTC)
    assert not overnight.coverage.missing_minutes


@pytest.mark.parametrize(
    ("frame", "friday_count", "monday_count"),
    [
        (Timeframe.M1, 65, 12),
        (Timeframe.M5, 13, 3),
        (Timeframe.M15, 5, 2),
        (Timeframe.M30, 3, 2),
        (Timeframe.M60, 2, 2),
        (Timeframe.DAILY, 1, 1),
    ],
)
def test_all_timeframes_and_session_boundaries(dataset, frame, friday_count, monday_count):
    candles = aggregate(dataset, frame, as_of=dataset.provenance.retrieved_at)
    friday = [candle.bar for candle in candles if candle.trading_date == FRIDAY]
    monday = [candle.bar for candle in candles if candle.trading_date == MONDAY]
    assert (len(friday), len(monday)) == (friday_count, monday_count)
    first, second = dataset.calendar.sessions
    assert friday[-1].close_time == first.segments[-1].closes
    assert monday[-1].close_time == second.segments[-1].closes
    assert sum(bar.volume for bar in monday) == sum(range(65, 77))
    if frame == Timeframe.M5:
        assert monday[1].close_time == second.segments[0].closes
        assert monday[2].open == dataset.bars[72].open
        assert friday[0] == Bar(
            dataset.bars[4].close_time, dataset.bars[4].available_at, 100, 107, 99, 106, 10
        )


def test_missing_minutes_and_late_arrivals_cannot_complete_a_bar(dataset):
    delayed = replace(dataset.bars[0], available_at=dataset.bars[8].available_at)
    full = replace(dataset, bars=(delayed, *dataset.bars[1:]))
    missing = replace(dataset, bars=dataset.bars[1:])
    assert not aggregate(full, Timeframe.M5, as_of=dataset.bars[4].available_at)
    complete = aggregate(full, Timeframe.M5, as_of=delayed.available_at)
    assert len(complete) == 1
    assert complete[0].bar.available_at == delayed.available_at
    assert not aggregate(dataset, Timeframe.M5, as_of=dataset.bars[4].close_time)
    assert not aggregate(full, Timeframe.DAILY, as_of=dataset.bars[63].available_at)
    as_of = dataset.provenance.retrieved_at
    assert [candle.trading_date for candle in aggregate(missing, Timeframe.DAILY, as_of=as_of)] == [
        MONDAY
    ]
    assert len(aggregate(missing, Timeframe.M5, as_of=as_of)) == 15


def test_research_vintage_and_synthetic_guards(dataset):
    cutoff = dataset.bars[5].available_at
    with pytest.raises(ValueError, match="Synthetic"):
        dataset.require_research_snapshot(cutoff)
    with pytest.raises(ValueError, match="documented"):
        replace(dataset.provenance, adjustment="split_adjusted")
    adjusted = replace(
        dataset,
        provenance=replace(
            dataset.provenance,
            synthetic=False,
            adjustment="split_adjusted",
            adjustment_notes="Fictional split policy calculated at snapshot cutoff",
        ),
    )
    with pytest.raises(ValueError, match="vintage"):
        aggregate(adjusted, Timeframe.M5, as_of=cutoff)
    adjusted.require_research_snapshot(dataset.provenance.retrieved_at)


def test_csv_provider(dataset, tmp_path):
    path = tmp_path / "bars.csv"
    bar = dataset.bars[0]
    with path.open("w", newline="", encoding="utf-8") as file:
        csv.writer(file).writerows(
            [
                COLUMNS,
                (
                    bar.close_time.isoformat().replace("+00:00", "Z"),
                    bar.available_at.isoformat(),
                    bar.open,
                    bar.high,
                    bar.low,
                    bar.close,
                    bar.volume,
                ),
            ]
        )
    provider = FileProvider(path)
    loaded = provider.load(dataset.instrument, dataset.calendar, dataset.provenance)
    assert loaded.bars == (bar,)
    with path.open("a", encoding="utf-8") as file:
        file.write("missing,time,100,103,99,102,0\n")
    with pytest.raises(ValueError, match="row 2"):
        provider.load(dataset.instrument, dataset.calendar, dataset.provenance)


def test_parquet_provider(dataset, tmp_path):
    pa = pytest.importorskip("pyarrow")
    parquet = pytest.importorskip("pyarrow.parquet")
    path = tmp_path / "bars.parquet"
    bar = dataset.bars[0]
    parquet.write_table(pa.table({name: [getattr(bar, name)] for name in COLUMNS}), path)
    provider = FileProvider(path)
    assert provider.load(dataset.instrument, dataset.calendar, dataset.provenance).bars == (bar,)
    parquet.write_table(pa.table({"wrong": [1]}), path)
    with pytest.raises(ValueError, match="canonical columns"):
        provider.load(dataset.instrument, dataset.calendar, dataset.provenance)


def test_local_store_round_trip_immutable_and_integrity(dataset, tmp_path):
    store = LocalStore(tmp_path / "historical")
    path = store.save(dataset)
    assert store.files() == (path,)
    assert store.load(*dataset.provenance.key) == dataset
    with pytest.raises(FileExistsError):
        store.save(replace(dataset, bars=dataset.bars[1:]))
    assert store.load(*dataset.provenance.key) == dataset
    second = replace(dataset, provenance=replace(dataset.provenance, version="2"))
    assert store.save(second) != path
    envelope = json.loads(path.read_text())
    envelope["dataset"]["bars"][0]["volume"] += 1
    path.write_text(json.dumps(envelope))
    with pytest.raises(ValueError, match="checksum"):
        store.read(path)


def test_demo_deterministic_and_labelled():
    first, second = demo_datasets()
    assert (first, second) == demo_datasets()
    assert first.instrument.symbol != second.instrument.symbol
    for sample in (first, second):
        assert sample.provenance.synthetic
        assert not sample.coverage.missing_minutes
        assert len(aggregate(sample, Timeframe.DAILY, as_of=sample.provenance.retrieved_at)) >= 20
