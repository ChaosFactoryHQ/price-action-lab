"""Streamlit entry point for the local historical dashboard."""

import os
import sqlite3
from pathlib import Path

from price_action_lab.dashboard.chart import CHART_CONFIG, build_figure
from price_action_lab.dashboard.pattern_demo import pattern_demos
from price_action_lab.dashboard.pattern_panel import (
    WORKSPACES,
    pattern_controls,
    render_workspace,
)
from price_action_lab.dashboard.pattern_store import PatternStore
from price_action_lab.dashboard.pattern_view import digest, pattern_run, series_scope
from price_action_lab.dashboard.style import CHART_STATE, HEADER
from price_action_lab.dashboard.view import chart_view
from price_action_lab.data.aggregation import Timeframe
from price_action_lab.data.demo import demo_datasets
from price_action_lab.data.storage import LocalStore

TIMEFRAMES = {
    "1 minute": Timeframe.M1,
    "5 minutes": Timeframe.M5,
    "15 minutes": Timeframe.M15,
    "30 minutes": Timeframe.M30,
    "60 minutes": Timeframe.M60,
    "Daily": Timeframe.DAILY,
}


def main() -> None:
    import streamlit as st

    st.set_page_config(
        page_title="Price Action Lab", layout="wide", initial_sidebar_state="collapsed"
    )
    st.html(HEADER)
    st.html(CHART_STATE, unsafe_allow_javascript=True)
    workshops = st.cache_data(pattern_demos)()
    datasets = [item.dataset for item in workshops] + list(st.cache_data(demo_datasets)())
    store = LocalStore(Path("data/historical"))
    for path in store.files():
        try:
            datasets.append(store.read(path))
        except (OSError, ValueError, KeyError, TypeError) as error:
            st.warning(f"Unable to read snapshot {path.name}: {error}")

    options = {
        (
            f"{item.instrument.symbol} · {item.instrument.name}"
            if item.provenance.provider == "Price Action Lab" and item.provenance.synthetic
            else f"{item.instrument.symbol} · {item.instrument.exchange.code} · "
            f"{item.provenance.dataset_id} v{item.provenance.version}"
        ): item
        for item in datasets
    }
    controls = st.columns((1.9, 1, 1.6, 0.95, 0.95), vertical_alignment="bottom")
    selected = controls[0].selectbox("Instrument and dataset", options)
    dataset = options[selected]
    timeframe_label = controls[1].selectbox("Timeframe", TIMEFRAMES, index=2)
    calendar = dataset.calendar
    dates = controls[2].date_input(
        "Trading dates",
        (calendar.first_date, calendar.last_date),
        min_value=calendar.first_date,
        max_value=calendar.last_date,
        key=f"dates-{selected}",
    )
    show_ema = controls[3].toggle("Show EMA 20", value=True)
    selected_levels = st.session_state.setdefault("levels_by_dataset", {})
    levels = selected_levels.setdefault(selected, [])
    reset = st.session_state.setdefault("chart_reset", 0)
    with controls[4].popover("Drawings", width="stretch"):
        st.caption("Use Draw line and Erase shape in the chart toolbar for trend lines.")
        price = st.number_input("Support / resistance price", min_value=0.0, format="%.4f")
        if st.button("Add horizontal level", disabled=price <= 0) and price not in levels:
            levels.append(price)
        if st.button("Clear horizontal levels", disabled=not levels):
            levels.clear()
        if st.button("Reset zoom and trend lines"):
            reset += 1
            st.session_state["chart_reset"] = reset

    st.sidebar.subheader("Chart settings")
    dark = st.sidebar.radio("Chart appearance", ("Dark", "Light")) == "Dark"
    st.sidebar.caption(
        "Drag to pan, scroll to zoom, or use the range slider to browse earlier bars."
    )

    provenance = dataset.provenance
    coverage = dataset.coverage
    status = "**Synthetic data**" if provenance.synthetic else "**Historical data**"
    with st.sidebar.expander("Dataset details"):
        st.caption(
            f"{provenance.source} · {provenance.adjustment.replace('_', ' ')} · "
            f"Calendar {calendar.source} v{calendar.version} ({calendar.exchange.timezone})"
        )
        if provenance.adjustment_notes:
            st.caption(provenance.adjustment_notes)
        st.caption(
            f"{len(coverage.missing_minutes):,} missing scheduled minutes · "
            f"{len(coverage.scheduled_closures):,} scheduled closed dates · "
            f"Snapshot {provenance.retrieved_at.isoformat()}"
        )
    if len(dates) != 2:
        st.info("Select both ends of the trading-date range.")
        return
    view = chart_view(dataset, TIMEFRAMES[timeframe_label], *dates, as_of=provenance.retrieved_at)
    if not view.scheduled_closes:
        st.info("No scheduled candle closes for the selected dates and timeframe.")
        return
    gaps = len(view.scheduled_closes) - len(view.points)
    timeframe = TIMEFRAMES[timeframe_label]
    scope = st.cache_data(series_scope)(dataset, timeframe)
    series = digest(scope)
    demo = next((item for item in workshops if item.dataset is dataset), None)
    ledger = PatternStore(
        Path(os.environ.get("PAL_PATTERN_LEDGER", "data/patterns/review.sqlite3"))
    )
    try:
        edits, reviews = (ledger.records(series, kind) for kind in ("context", "review"))
    except (OSError, ValueError, sqlite3.Error) as error:
        st.error(f"Unable to read the local pattern ledger: {error}")
        return
    pattern_control, context_control, workspace_control = st.columns(
        (1, 1.2, 2.8), vertical_alignment="bottom"
    )
    if st.session_state.pop("open_manual_context", False):
        st.session_state["pattern_context_mode"] = "Manual retrospective"
    mode = context_control.selectbox(
        "Context source", ("Dataset preset", "Manual retrospective"), key="pattern_context_mode"
    )
    workspace = workspace_control.radio(
        "Pattern workspace", WORKSPACES, horizontal=True, label_visibility="collapsed"
    )
    labels, layers, pick = pattern_controls(st, pattern_control)
    retrospective = mode == "Manual retrospective"
    if retrospective:
        timing = "Manual retrospective context · structural review only; no historical eligibility"
    elif demo:
        timing = "Scripted synthetic context · assumed trigger timing"
    else:
        timing = "No preset context · use Qualify context to define a retrospective range"
    gap_status = f" · **{gaps:,} unavailable** (× in volume)" if gaps else ""
    st.caption(
        f"{status} · {provenance.provider} · v{provenance.version} · UTC · {timing}{gap_status}"
    )
    run = st.cache_data(pattern_run)(
        dataset,
        timeframe,
        scope,
        demo.contexts if demo else (),
        edits if retrospective else None,
        demo_tick=demo.tick if demo else None,
    )
    rows = run.visible(view.scheduled_closes)
    revision = f"{selected}|{timeframe_label}|{dates}|{reset}"
    figure = build_figure(
        view,
        currency=dataset.instrument.currency,
        dark=dark,
        show_ema=show_ema,
        levels=tuple(levels),
        revision=revision,
        pattern_rows=rows,
        pattern_labels=tuple(labels),
        pattern_layers=tuple(layers),
        pick_candles=pick,
    )
    selection = {"on_select": "rerun", "selection_mode": "points"} if pick else {}
    response = st.plotly_chart(
        figure,
        width="stretch",
        theme=None,
        config=CHART_CONFIG,
        key=f"chart-{revision}",
        **selection,
    )
    render_workspace(
        st,
        workspace,
        run,
        rows,
        view.scheduled_closes,
        response if pick else None,
        series,
        ledger,
        edits,
        reviews,
        retrospective,
        revision,
    )


if __name__ == "__main__":
    main()
