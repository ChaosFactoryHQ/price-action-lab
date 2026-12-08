"""Plotly rendering for an already prepared chart view."""

from .pattern_chart import add_pattern_traces
from .view import ChartView

DARK = {
    "paper": "#101923",
    "plot": "#141f2b",
    "ink": "#e7edf2",
    "grid": "#2b3948",
    "up": "#4bd5ad",
    "down": "#ff838c",
    "average": "#ffc570",
    "gap": "#d9a8f5",
}
LIGHT = {
    "paper": "#ffffff",
    "plot": "#f6f8fb",
    "ink": "#25364b",
    "grid": "#d8e2ec",
    "up": "#087e67",
    "down": "#be3e48",
    "average": "#9f5c05",
    "gap": "#794395",
}
CHART_CONFIG = {
    "displaylogo": False,
    "displayModeBar": True,
    "scrollZoom": True,
    "modeBarButtonsToAdd": ["drawline", "eraseshape"],
    "modeBarButtonsToRemove": ["lasso2d", "select2d", "toImage"],
}


def build_figure(
    view: ChartView,
    *,
    currency: str,
    dark: bool,
    show_ema: bool,
    levels: tuple[float, ...] = (),
    revision: str = "",
    pattern_rows: tuple[dict, ...] = (),
    pattern_labels: tuple[str, ...] = (),
    pattern_layers: tuple[str, ...] = (),
    pick_candles: bool = False,
):
    import plotly.graph_objects as go
    from plotly.subplots import make_subplots

    palette = DARK if dark else LIGHT
    points = {point.candle.bar.close_time: point for point in view.points}
    closes = view.scheduled_closes
    slots = {close: index for index, close in enumerate(closes)}
    bars = [point.candle.bar for point in view.points]
    positions = [slots[bar.close_time] for bar in bars]
    scheduled_bars = [points[close].candle.bar if close in points else None for close in closes]
    labels = [
        f"<b>{bar.close_time:%Y-%m-%d %H:%M} UTC</b><br>"
        f"Open {bar.open:g} · High {bar.high:g}<br>"
        f"Low {bar.low:g} · Close {bar.close:g}<br>"
        f"Volume {bar.volume:,}<br>"
        f"Available {bar.available_at:%Y-%m-%d %H:%M:%S} UTC"
        if bar is not None
        else ""
        for bar in scheduled_bars
    ]
    figure = make_subplots(
        rows=2, cols=1, shared_xaxes=True, row_heights=[0.79, 0.21], vertical_spacing=0.035
    )
    figure.add_trace(
        go.Candlestick(
            x=list(range(len(closes))),
            open=[bar.open if bar is not None else None for bar in scheduled_bars],
            high=[bar.high if bar is not None else None for bar in scheduled_bars],
            low=[bar.low if bar is not None else None for bar in scheduled_bars],
            close=[bar.close if bar is not None else None for bar in scheduled_bars],
            name="OHLCV",
            hovertext=labels,
            hoverinfo="text",
            line={"width": 1},
            increasing_line_color=palette["up"],
            decreasing_line_color=palette["down"],
        ),
        row=1,
        col=1,
    )
    if show_ema:
        figure.add_trace(
            go.Scatter(
                x=list(range(len(closes))),
                y=[points[close].ema20 if close in points else None for close in closes],
                name="EMA 20",
                mode="lines",
                line={"color": palette["average"], "width": 1.4},
                hoverinfo="skip",
                connectgaps=False,
            ),
            row=1,
            col=1,
        )
    figure.add_trace(
        go.Bar(
            x=positions,
            y=[bar.volume for bar in bars],
            name="Volume",
            width=0.68,
            marker_color=[
                palette["up"] if bar.close >= bar.open else palette["down"] for bar in bars
            ],
            opacity=0.68,
            text=[labels[index] for index in positions],
            hoverinfo="text",
            showlegend=False,
        ),
        row=2,
        col=1,
    )
    gaps = [close for close in closes if close not in points]
    if gaps:
        figure.add_trace(
            go.Scatter(
                x=[slots[close] for close in gaps],
                y=[0] * len(gaps),
                name="Unavailable candle",
                mode="markers",
                marker={"symbol": "x", "size": 8, "color": palette["gap"]},
                text=[
                    f"{close:%Y-%m-%d %H:%M} UTC<br>No complete candle at cutoff" for close in gaps
                ],
                hoverinfo="text",
                cliponaxis=False,
            ),
            row=2,
            col=1,
        )
    if view.annotations:
        figure.add_trace(
            go.Scatter(
                x=[slots[mark.close_time] for mark in view.annotations],
                y=[mark.price for mark in view.annotations],
                text=[mark.label for mark in view.annotations],
                mode="markers+text",
                textposition="top center",
                name="Annotations",
            ),
            row=1,
            col=1,
        )
    for price in levels:
        figure.add_trace(
            go.Scatter(
                x=[-0.5, len(closes) - 0.5],
                y=[price, price],
                mode="lines",
                name=f"Level {price:g}",
                line={"dash": "dash", "color": palette["average"], "width": 1},
                hoverinfo="name",
                showlegend=False,
            ),
            row=1,
            col=1,
        )
    if pattern_rows:
        add_pattern_traces(
            figure, closes, points, pattern_rows, pattern_labels, pattern_layers, palette["ink"]
        )
    if pick_candles:
        figure.add_trace(
            go.Scatter(
                x=positions,
                y=[bar.close for bar in bars],
                customdata=[[bar.close_time.isoformat()] for bar in bars],
                mode="markers",
                name="Pick candle",
                showlegend=False,
                marker={"size": 7, "symbol": "circle-open", "color": "#4e8be6"},
                hovertemplate="Select candle<extra></extra>",
            ),
            row=1,
            col=1,
        )
    figure.update_layout(
        template="plotly_dark" if dark else "plotly_white",
        height=465,
        margin={"t": 43, "r": 20, "b": 30, "l": 15},
        paper_bgcolor=palette["paper"],
        plot_bgcolor=palette["plot"],
        font={"color": palette["ink"], "size": 11},
        legend={"orientation": "h", "y": 1.10, "x": 0},
        modebar={
            "bgcolor": palette["paper"],
            "color": palette["ink"],
            "activecolor": palette["average"],
        },
        hovermode="closest",
        hoverdistance=15,
        spikedistance=-1,
        dragmode="pan",
        clickmode="event+select" if pick_candles else "event",
        showlegend=True,
        newshape={"line": {"color": palette["average"], "width": 2}},
        uirevision=revision,
        editrevision=revision,
        meta={"priceActionLabChart": revision},
    )
    # Keep the complete scheduled series available to the slider. Only the initial viewport is cut.
    extent = [-0.5, len(closes) - 0.5]
    first_slot = positions[-100] if len(positions) >= 100 else max(0, len(closes) - 100)
    viewport = [first_slot - 0.5, extent[1]]
    figure.update_xaxes(
        type="linear",
        range=viewport,
        minallowed=extent[0],
        maxallowed=extent[1],
        showspikes=True,
        spikecolor=palette["ink"],
        spikedash="dot",
        spikemode="across",
        spikesnap="cursor",
        gridcolor=palette["grid"],
        rangeslider_visible=False,
    )
    figure.update_xaxes(
        tickformat="d",
        nticks=8,
        labelalias={str(i): close.strftime("%b %d · %H:%M") for i, close in enumerate(closes)},
        rangeslider={"visible": True, "thickness": 0.085, "range": extent},
        row=2,
        col=1,
    )
    figure.update_yaxes(
        showspikes=True,
        spikecolor=palette["ink"],
        spikedash="dot",
        spikemode="across",
        spikesnap="cursor",
        gridcolor=palette["grid"],
        side="right",
        automargin=True,
    )
    figure.update_yaxes(title_text=currency, row=1, col=1)
    figure.update_yaxes(title_text="Volume", rangemode="tozero", row=2, col=1)
    return figure
