"""Projection of detector events onto chart candle coordinates."""

from collections import defaultdict
from html import escape

from .pattern_view import EXTRA_LAYERS

# Hue and marker shape both identify the layer.
_MARKS = {
    "candidate": ("circle-open", "#4e8be6", 6),
    "structure": ("diamond", "#7087d3", 8),
    "trigger": ("triangle-up", "#5bb46d", 9),
    "ambiguity": ("diamond-open", "#bf77ec", 11),
    "market_structure_reset": ("square", "#e5a74e", 8),
    "data_quality_reset": ("square-open", "#bf77ec", 9),
    "session_reset": ("line-ns-open", "#7d99b2", 12),
}


def add_pattern_traces(figure, closes, points, rows, labels, layers, ink):
    import plotly.graph_objects as go

    indices = {close.isoformat(): index for index, close in enumerate(closes)}
    candles = {close.isoformat(): point.candle.bar for close, point in points.items()}
    price_span = max((bar.high for bar in candles.values()), default=0) - min(
        (bar.low for bar in candles.values()), default=0
    )
    volume_height = max(1, max((bar.volume for bar in candles.values()), default=0) * 0.13)
    groups = defaultdict(list)
    lanes = defaultdict(int)
    for row in rows:
        slot = row["slot_id"]
        layer = row["layer"]
        if slot not in indices or layer is None:
            continue
        text = ""
        if layer == "structure":
            text = row["label"] if row["label"] in labels else ""
            if row["label"] is None and "extended" in layers:
                text = row["raw_label"]
        if not text and layer not in layers:
            continue
        bar = candles.get(slot)
        if bar is None:
            if layer not in ("data_quality_reset", "session_reset", "market_structure_reset"):
                continue
            panel, price = 2, volume_height * (1 + lanes[slot, "volume"] * 0.6)
            lanes[slot, "volume"] += 1
        else:
            direction = -1 if row["side"] != "L" else 1
            lane = lanes[slot, direction]
            lanes[slot, direction] += 1
            spacing = max(price_span * 0.020, (bar.high - bar.low) * 0.16, bar.close * 0.000015)
            panel = 1
            price = (bar.low if direction < 0 else bar.high) + direction * spacing * (1 + lane)
        groups[layer, panel, bool(text)].append((indices[slot], price, text, _hover(row)))
    for (layer, panel, labelled), projected in groups.items():
        symbol, color, size = _MARKS[layer]
        figure.add_trace(
            go.Scatter(
                x=[item[0] for item in projected],
                y=[item[1] for item in projected],
                mode="markers+text" if labelled else "markers",
                text=[item[2] for item in projected],
                textposition="middle right",
                textfont={"color": ink, "size": 11},
                hovertext=[item[3] for item in projected],
                hoverinfo="text",
                marker={"symbol": symbol, "size": size, "color": color},
                name=EXTRA_LAYERS[layer],
                showlegend=False,
                cliponaxis=False,
            ),
            row=panel,
            col=1,
        )


def _hover(row):
    classification = row.get("label") or row.get("raw_label") or EXTRA_LAYERS[row["layer"]]
    return "<br>".join(
        escape(str(item))
        for item in (
            classification,
            row["slot_id"],
            f"Correction {row['correction_id']}"
            if row["correction_id"]
            else "No active correction",
            f"Known {row['available_at']}",
            row.get("reason") or row.get("status") or row["scope"]["context_mode"],
        )
    )
