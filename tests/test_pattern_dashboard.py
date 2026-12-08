"""Integration tests for the dashboard projection, retrospective context and local review."""

import csv
import io
import json
from dataclasses import replace
from datetime import datetime
from pathlib import Path

import pytest

from price_action_lab.dashboard.chart import build_figure
from price_action_lab.dashboard.pattern_demo import pattern_demos
from price_action_lab.dashboard.pattern_store import STANDARD_LABELS, PatternStore
from price_action_lab.dashboard.pattern_view import (
    EXTRA_LAYERS,
    digest,
    export,
    pattern_run,
    series_scope,
    summary,
)
from price_action_lab.dashboard.view import chart_view
from price_action_lab.data.aggregation import Timeframe
from price_action_lab.patterns.bar_counting import calendar_slots


@pytest.fixture(scope="module")
def demo():
    return pattern_demos()[0]


def run_demo(demo, timeframe=Timeframe.M15, edits=None):
    return pattern_run(
        demo.dataset,
        timeframe,
        series_scope(demo.dataset, timeframe),
        demo.contexts,
        edits,
        demo_tick=demo.tick,
    )


def candles(demo, timeframe):
    dataset = demo.dataset
    return chart_view(
        dataset,
        timeframe,
        dataset.calendar.first_date,
        dataset.calendar.last_date,
        as_of=dataset.provenance.retrieved_at,
    )


def test_demo_covers_both_counts_and_authored_timing(demo):
    run = run_demo(demo)
    assert run == run_demo(demo)
    counts, progress = summary(run.rows, [])
    assert all(counts[label] > 0 for label in STANDARD_LABELS)
    assert counts["Extended attempts"] == 4
    assert counts["Ambiguous outside bars"] == 2
    assert counts["Eligible trigger observations"] == 17
    assert progress == 0
    assert {row["layer"] for row in run.rows} >= {
        "candidate",
        "structure",
        "trigger",
        "ambiguity",
        "market_structure_reset",
        "data_quality_reset",
        "session_reset",
    }
    by_close = {
        point.candle.bar.close_time.isoformat(): point.candle.bar
        for point in candles(demo, Timeframe.M15).points
    }
    assert any(
        row["label"] == "H2" and by_close[row["slot_id"]].close < by_close[row["slot_id"]].open
        for row in run.rows
    )
    assert any(
        row["label"] == "L2" and by_close[row["slot_id"]].close > by_close[row["slot_id"]].open
        for row in run.rows
    )
    assert all(row["availability"] == "assumed" for row in run.rows if row["layer"] == "trigger")


@pytest.mark.parametrize("timeframe", [Timeframe.M15, Timeframe.M30, Timeframe.DAILY])
def test_overlays_use_exact_candle_or_missing_slot_positions(demo, timeframe):
    pytest.importorskip("plotly.graph_objects")
    view = candles(demo, timeframe)
    run = run_demo(demo, timeframe)
    rows = run.visible(view.scheduled_closes)
    figure = build_figure(
        view,
        currency="USD",
        dark=True,
        show_ema=True,
        levels=(4184,),
        pattern_rows=rows,
        pattern_labels=("H2", "L2"),
        pattern_layers=("data_quality_reset",),
        pick_candles=True,
    )
    labelled = [trace for trace in figure.data if getattr(trace, "mode", None) == "markers+text"]
    expected = {(row["slot_id"], row["label"]) for row in rows if row["label"] in {"H2", "L2"}}
    actual = {
        (view.scheduled_closes[index].isoformat(), label)
        for trace in labelled
        for index, label in zip(trace.x, trace.text)
    }
    assert expected == actual
    gap_traces = [
        trace for trace in figure.data if trace.name == EXTRA_LAYERS["data_quality_reset"]
    ]
    assert {
        view.scheduled_closes[index].isoformat() for trace in gap_traces for index in trace.x
    } == {row["slot_id"] for row in rows if row["layer"] == "data_quality_reset"}
    assert all(trace.yaxis == "y2" for trace in gap_traces)
    (picker,) = [trace for trace in figure.data if trace.name == "Pick candle"]
    assert all(
        view.scheduled_closes[index].isoformat() == pick[0]
        for index, pick in zip(picker.x, picker.customdata)
    )
    assert figure.layout.xaxis.matches == "x2"
    assert figure.layout.xaxis2.rangeslider.visible
    assert {"OHLCV", "Volume", "EMA 20", "Level 4184"} <= {trace.name for trace in figure.data}


def test_raw_labels_and_separate_categorical_markers(demo):
    pytest.importorskip("plotly.graph_objects")
    view = candles(demo, Timeframe.M15)
    rows = run_demo(demo).rows
    figure = build_figure(
        view,
        currency="USD",
        dark=False,
        show_ema=False,
        pattern_rows=rows,
        pattern_layers=tuple(EXTRA_LAYERS),
    )
    labels = [
        label
        for trace in figure.data
        if getattr(trace, "mode", None) == "markers+text"
        for label in trace.text
    ]
    assert set(labels) == {"H5", "H6", "L5", "L6"}
    assert set(EXTRA_LAYERS.values()) - {"Extended raw counts"} <= {
        trace.name for trace in figure.data
    }
    assert (
        len({trace.marker.symbol for trace in figure.data if trace.name in EXTRA_LAYERS.values()})
        >= 6
    )


def test_retrospective_clock_is_conservative_and_context_changes_version(demo, tmp_path):
    scope = series_scope(demo.dataset, Timeframe.M15)
    store = PatternStore(tmp_path / "ledger.sqlite3")
    slots = calendar_slots(demo.dataset.calendar, Timeframe.M15)
    series = digest(scope)
    original = run_demo(demo)
    first = store.save_context(
        series,
        start=slots[0].id,
        end=slots[13].id,
        qualification="bull_pullback",
        note="blind review",
        scope=scope,
    )
    loaded = PatternStore(store.path).records(series, "context")
    assert loaded == [first]
    retrospective = run_demo(demo, edits=loaded)
    assert retrospective.scope["context_mode"] == "manual_retrospective"
    assert retrospective.run_id != original.run_id
    assert any(row["label"] == "H2" for row in retrospective.rows)
    assert not any(row["layer"] == "trigger" for row in retrospective.rows)
    assert all(
        datetime.fromisoformat(row["available_at"]) >= datetime.fromisoformat(first["recorded_at"])
        for row in retrospective.rows
    )
    assert all("ready_at" not in row for row in retrospective.rows)
    second = store.save_context(
        series,
        start=slots[1].id,
        end=slots[4].id,
        qualification=None,
        note="neutral override",
        scope=scope,
    )
    changed = run_demo(demo, edits=loaded + [second])
    assert changed.scope["context_version"] != retrospective.scope["context_version"]
    neutral = {slot.id for slot in slots[1:5]}
    assert not any(
        row["layer"] == "structure" and row["slot_id"] in neutral for row in changed.rows
    )
    assert run_demo(demo).rows == original.rows


def test_sqlite_review_history_export_and_scope_isolation(demo, tmp_path):
    path = tmp_path / "patterns.sqlite3"
    store = PatternStore(path)
    run = run_demo(demo)
    series = digest(series_scope(demo.dataset, Timeframe.M15))
    row = next(row for row in run.rows if row["label"] == "H2")
    private_note = "=1+1"
    scope = dict(series=series, scope=run.scope, run_id=run.run_id, slot=row["slot_id"])
    first = store.save_review(**scope, action="Accept", note="", classification=None, proposal=row)
    corrected = PatternStore(path).save_review(
        **scope, action="Correct", note=private_note, classification="H3", proposal=row
    )
    missed = store.save_review(
        **scope, action="Add missed pattern", note="manually observed", classification="L2"
    )
    notes = store.save_review(
        **scope, action="Add note", note="checking context", classification=None, proposal=row
    )
    rejected = store.save_review(
        **scope,
        action="Reject",
        note="correction boundary disputed",
        classification=None,
        proposal=row,
    )
    ambiguous = store.save_review(
        **scope,
        action="Mark ambiguous",
        note="reviewer could not resolve the path",
        classification=None,
        proposal=row,
    )
    assert corrected["supersedes"] == first["id"]
    assert notes["supersedes"] == corrected["id"]
    assert corrected["proposal"]["label"] == "H2" and missed["proposal_id"] is None
    scope_keys = {
        "dataset_id",
        "dataset_version",
        "dataset_checksum",
        "instrument",
        "timeframe",
        "context_version",
        "detector_version",
        "policy_version",
    }
    assert scope_keys <= corrected["scope"].keys()
    history = PatternStore(path).records(series, "review")
    assert history == [first, corrected, missed, notes, rejected, ambiguous]
    assert ambiguous["supersedes"] == rejected["id"]
    assert not store.records(digest(series_scope(demo.dataset, Timeframe.M30)), "review")
    assert not store.records(series, "context")
    assert summary(run.rows, history)[1] == 1
    assert json.loads(export(history, "JSON")) == history
    assert list(csv.DictReader(io.StringIO(export(history, "CSV"))))[1]["note"] == "'=1+1"
    with pytest.raises(ValueError, match="must match"):
        store.save_review(
            **(scope | {"slot": "other"}),
            action="Reject",
            note="wrong bar",
            classification=None,
            proposal=row,
        )


def test_manual_context_on_unverified_snapshot_never_yields_eligible_triggers(demo, tmp_path):
    # Re-use fictional values while exercising the conservative non-workshop policy.
    dataset = replace(demo.dataset, provenance=replace(demo.dataset.provenance, synthetic=False))
    scope = series_scope(dataset, Timeframe.M15)
    slots = calendar_slots(dataset.calendar, Timeframe.M15)
    store = PatternStore(tmp_path / "archived.sqlite3")
    edit = store.save_context(
        digest(scope),
        start=slots[0].id,
        end=slots[13].id,
        qualification="bull_pullback",
        note="retroactive examination",
        scope=scope,
    )
    run = pattern_run(dataset, Timeframe.M15, scope, (), [edit])
    assert any(row["label"] == "H2" for row in run.rows)
    assert all(row["layer"] != "trigger" for row in run.rows)
    assert all(row["availability"] == "unknown" for row in run.rows if row["kind"] == "Attempt")
    assert any(row.get("status") == "no_tick" for row in run.rows)


def test_streamlit_context_review_and_fresh_session(tmp_path, monkeypatch):
    testing = pytest.importorskip("streamlit.testing.v1")
    pytest.importorskip("plotly")
    monkeypatch.setenv("PAL_PATTERN_LEDGER", str(tmp_path / "ui.sqlite3"))
    app_path = Path(__file__).resolve().parents[1] / "src/price_action_lab/dashboard/app.py"

    def widget(app, kind, label):
        return next(item for item in getattr(app, kind) if item.label == label)

    app = testing.AppTest.from_file(str(app_path), default_timeout=15).run()
    assert not app.exception
    widget(app, "radio", "Pattern workspace").set_value("Verify").run()
    widget(app, "button", "Save review").click().run()
    assert not app.exception
    assert any(message.value == "Review saved to local history." for message in app.success)
    widget(app, "radio", "Pattern workspace").set_value("Qualify context").run()
    first = widget(app, "selectbox", "Inspection candle").options[0]
    # The API opts into formatting; use the underlying UTC value.
    widget(app, "selectbox", "Inspection candle").set_value(
        calendar_slots(pattern_demos()[0].dataset.calendar, Timeframe.M15)[0].id
    ).run()
    assert first.endswith("UTC")
    widget(app, "text_input", "Context note").input(
        "Test manual correction",
    ).run()
    widget(app, "button", "Save context boundary").click().run()
    assert not app.exception
    assert widget(app, "selectbox", "Context source").value == "Manual retrospective"
    widget(app, "radio", "Pattern workspace").set_value("Summary & export").run()
    assert not app.exception and len(app.get("download_button")) == 2

    reloaded = testing.AppTest.from_file(str(app_path), default_timeout=15).run()
    widget(reloaded, "radio", "Pattern workspace").set_value("Verify").run()
    assert not reloaded.exception
    assert any("Accept" in frame.value.to_string() for frame in reloaded.dataframe)
    widget(reloaded, "radio", "Pattern workspace").set_value("Qualify context").run()
    assert any("Test manual correction" in frame.value.to_string() for frame in reloaded.dataframe)
