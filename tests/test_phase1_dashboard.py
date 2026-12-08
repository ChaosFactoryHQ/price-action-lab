from dataclasses import replace
from datetime import timedelta
from pathlib import Path

import pytest

from price_action_lab.dashboard.chart import CHART_CONFIG, build_figure
from price_action_lab.dashboard.view import Annotation, chart_view
from price_action_lab.data.aggregation import Timeframe
from price_action_lab.data.demo import demo_datasets
from price_action_lab.indicators.ema import ema


def test_ema_seed_warmup_and_causality():
    values = list(range(1, 23))
    results = ema(values)
    assert results[:19] == (None,) * 19
    assert results[19:] == pytest.approx((10.5, 11.5, 12.5))
    assert ema(values[:21]) == results[:21]
    impulse = [10] * 20 + [31, 10]
    assert ema(impulse)[19:] == pytest.approx((10, 12, 12 - 4 / 21))
    assert ema([2, 3], 1) == (2, 3)
    assert ema([]) == ()
    with pytest.raises(ValueError, match="positive integer"):
        ema(values, 0)


def test_chart_range_preserves_ema_history_and_filters_annotations():
    dataset = demo_datasets()[0]
    end = dataset.calendar.last_date
    cutoff = dataset.provenance.retrieved_at
    last = dataset.bars[-1]
    marks = (
        Annotation(last.close_time, cutoff, last.close, "Example"),
        Annotation(last.close_time, cutoff + timedelta(minutes=1), last.close, "Future"),
    )
    clipped = chart_view(dataset, Timeframe.DAILY, end, end, as_of=cutoff, annotations=marks)
    full = chart_view(dataset, Timeframe.DAILY, dataset.calendar.first_date, end, as_of=cutoff)
    assert clipped.points == full.points[-1:]
    assert clipped.points[0].ema20 is not None
    assert clipped.points[0].ema_available_at == cutoff
    assert clipped.annotations == marks[:1]
    earlier = chart_view(
        dataset, Timeframe.DAILY, end, end, as_of=cutoff - timedelta(seconds=1), annotations=marks
    )
    assert not earlier.points
    assert not earlier.annotations


def test_plotly_trace_configuration():
    pytest.importorskip("plotly")
    dataset = demo_datasets()[0]
    day = dataset.calendar.last_date
    view = chart_view(dataset, Timeframe.M15, day, day, as_of=dataset.provenance.retrieved_at)
    figure = build_figure(view, currency="USD", dark=True, show_ema=True, levels=(101.0,))
    assert [trace.type for trace in figure.data] == ["candlestick", "scatter", "bar", "scatter"]
    assert figure.data[0].x == figure.data[2].x
    assert "Volume" in figure.data[0].hovertext[0]
    assert figure.layout.xaxis.matches == "x2"
    assert figure.data[-1].y == (101.0, 101.0)
    assert CHART_CONFIG["scrollZoom"] and "drawline" in CHART_CONFIG["modeBarButtonsToAdd"]
    light = build_figure(view, currency="USD", dark=False, show_ema=False)
    assert [trace.type for trace in light.data] == ["candlestick", "bar"]


def test_chart_compresses_only_scheduled_closures():
    pytest.importorskip("plotly")
    dataset = demo_datasets()[0]
    previous, following = dataset.calendar.sessions[0:2]
    before = previous.segments[-1].closes
    after = following.segments[0].minute_ends()[0]
    assert after - before > timedelta(days=2)
    missing = following.segments[0].minute_ends()[1]
    incomplete = replace(
        dataset, bars=tuple(bar for bar in dataset.bars if bar.close_time != missing)
    )
    view = chart_view(
        incomplete,
        Timeframe.M1,
        previous.trading_date,
        following.trading_date,
        as_of=dataset.provenance.retrieved_at,
    )
    figure = build_figure(view, currency="USD", dark=True, show_ema=True)
    left = view.scheduled_closes.index(before)
    right = view.scheduled_closes.index(after)
    assert right == left + 1
    assert figure.data[0].x[right] - figure.data[0].x[left] == 1
    assert f"{after:%Y-%m-%d %H:%M} UTC" in figure.data[0].hovertext[right]
    missing_slot = view.scheduled_closes.index(missing)
    assert figure.data[0].close[missing_slot] is None
    assert figure.data[1].y[missing_slot] is None
    assert figure.data[3].x == (missing_slot,)
    assert "No complete candle" in figure.data[3].text[0]
    assert figure.layout.xaxis2.range[1] - figure.layout.xaxis2.range[0] == 100
    assert figure.layout.xaxis2.rangeslider.range == (-0.5, len(view.scheduled_closes) - 0.5)
    assert dataset.bars[0].close_time == view.points[0].candle.bar.close_time


def test_streamlit_smoke():
    pytest.importorskip("plotly")
    testing = pytest.importorskip("streamlit.testing.v1")
    path = Path(__file__).resolve().parents[1] / "src/price_action_lab/dashboard/app.py"
    app = testing.AppTest.from_file(str(path), default_timeout=15).run()
    assert not app.exception
    assert "Price Action Lab" in app.get("html")[0].proto.body
    assert any("Synthetic data" in caption.value for caption in app.caption)
    assert app.get("plotly_chart")
    app.selectbox[1].set_value("Daily").run()
    app.toggle[0].set_value(False).run()
    assert not app.exception
    assert app.get("plotly_chart")
