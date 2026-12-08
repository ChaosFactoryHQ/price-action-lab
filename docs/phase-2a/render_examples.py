"""Render the hand-labelled review fixtures to an offline candlestick gallery."""

import argparse
import json
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def table_row(*values):
    return "<tr>" + "".join(f"<td>{escape(str(value))}</td>" for value in values) + "</tr>"


def candle_chart(bars, expected):
    width, bottom, top = 640, 174, 22
    lo = min(bar[2] for bar in bars if bar is not None)
    hi = max(bar[1] for bar in bars if bar is not None)
    spread = max(1, hi - lo)

    def y(price):
        return round(bottom - 5 - (price - lo) * (bottom - top - 10) / spread, 2)

    step = (width - 78) / len(bars)
    body_width = min(26, step * 0.42)
    marks = []
    for price in sorted({lo, hi, (lo + hi) / 2}):
        level = y(price)
        marks.append(f'<path class="grid" d="M38 {level} H595"/>')
        marks.append(f'<text x="602" y="{level + 4:g}">{price:g}</text>')
    for index, bar in enumerate(bars, 1):
        x = round(39 + (index - 0.5) * step, 2)
        label = escape(expected.get(str(index), ""))
        if bar is None:
            marks.append(f'<path class="gap" d="M{x} 24 V171"/>')
        else:
            opening, high, low, closing = bar
            colour = "up" if closing > opening else "down" if closing < opening else "flat"
            body_y = y(max(opening, closing))
            body_height = max(2, y(min(opening, closing)) - body_y)
            marks.append(
                f'<g class="{colour}"><title>B{index} · Open {opening} · High {high} · '
                f"Low {low} · Close {closing}</title>"
                f'<path d="M{x} {y(high)} V{y(low)}"/>'
                f'<rect x="{x - body_width / 2:g}" y="{body_y:g}" '
                f'width="{body_width:g}" height="{body_height:g}"/></g>'
            )
        marks.append(f'<text class="center" x="{x}" y="193">B{index}</text>')
        if label:
            short = label.split(" @")[0]
            if len(short) > 13:
                short = "reset" if short.startswith("reset") else short.split(";")[0]
            if len(short) > 13:
                short = "see table"
            marks.append(f'<text class="tag center" x="{x}" y="210">{short}</text>')
    return (
        f'<svg viewBox="0 0 {width} 221" role="img" '
        'aria-label="Synthetic OHLC candlestick chart; exact data below">'
        + "".join(marks)
        + "</svg>"
    )


def case_article(case, defaults):
    expected = case["expected_structure"]
    settings = case.get("policies", {})
    events = {event["bar"]: event for event in case.get("events", [])}
    entry = case.get("expected_entry", {})
    rows = []
    start = 0
    duration = defaults["bar_seconds"]
    for index, bar in enumerate(case["bars"], 1):
        event = dict(events.get(index, {}))
        start = event.pop("start_s", start)
        close = start + duration
        delay = event.pop("availability_delay_s", 0)
        description = ", ".join(f"{key}={value}" for key, value in event.items() if key != "bar")
        rows.append(
            table_row(
                f"B{index}",
                f"{start}–{close}",
                close + delay if bar is not None else "—",
                *(bar if bar is not None else ("—",) * 4),
                expected.get(str(index), "—"),
                entry.get(str(index), "—"),
                description or "—",
            )
        )
        start = close
    columns = (
        "Bar",
        "Slot (s)",
        "Ready (s)",
        "O",
        "H",
        "L",
        "C",
        "Structure",
        "Entry result for candidate on this row",
        "Input event",
    )
    context = escape(case["context"].replace("_", " "))
    overrides = escape(", ".join(f"{name}={value}" for name, value in settings.items()))
    return (
        f'<article id="{escape(case["id"])}">'
        f"<h2>{escape(case['id'])} · {escape(case['title'])}</h2>"
        f'<p class="context">{context}{" · " + overrides if overrides else ""}</p>'
        f"<p>{escape(case['rationale'])}</p>{candle_chart(case['bars'], expected)}"
        '<div class="table"><table><thead><tr>'
        + "".join(f"<th scope='col'>{item}</th>" for item in columns)
        + "</tr></thead><tbody>"
        + "".join(rows)
        + "</tbody></table></div></article>"
    )


def render(payload):
    assert payload["synthetic"] is True
    cases = payload["cases"]
    ids = {case["id"] for case in cases}
    assert len(cases) >= 30 and len(ids) == len(cases)
    for case in cases:
        bars = case["bars"]
        assert any(bar is not None for bar in bars)
        assert all(
            bar is None or 0 < bar[2] <= min(bar[0], bar[3]) <= max(bar[0], bar[3]) <= bar[1]
            for bar in bars
        )
        for field in ("expected_structure", "expected_entry"):
            assert all(1 <= int(index) <= len(bars) for index in case.get(field, {}))
    links = "".join(
        f'<li><a href="#{escape(case["id"])}">{escape(case["id"])} {escape(case["title"])}</a></li>'
        for case in cases
    )
    defaults = " · ".join(f"{key}={value}" for key, value in payload["defaults"].items())
    articles = "".join(case_article(case, payload["defaults"]) for case in cases)
    return f"""<!doctype html>
<html lang="en">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Phase 2A · Synthetic bar-count review</title>
<style>
:root {{ color-scheme:light; font:16px/1.5 system-ui,sans-serif;
         color:#182935; background:#eef3f6 }}
main {{ max-width:1040px; margin:auto; padding:24px }}
header,nav,article {{ background:white; padding:20px; border:1px solid #cdd9e0;
                      border-radius:10px; margin-bottom:18px }}
h1,h2 {{ line-height:1.18; margin:0 0 .6rem }}
a {{ color:#125d76 }}
.context,small {{ color:#415d6c }}
nav ul {{ columns:2; padding-left:22px }}
svg {{ display:block; width:100%; max-width:760px; background:#f7fafc;
       border:1px solid #d7e0e5; margin:16px 0 }}
svg text {{ fill:#354b59; font:11px system-ui,sans-serif }}
.center {{ text-anchor:middle }}
svg .tag {{ fill:#4e3078; font-weight:700 }}
.grid {{ stroke:#cbd7df }}
.gap {{ stroke:#735295; stroke-width:2; stroke-dasharray:4 4 }}
.up {{ fill:#147a68; stroke:#147a68 }}
.down {{ fill:#a93649; stroke:#a93649 }}
.flat {{ fill:#435568; stroke:#435568 }}
.table {{ overflow-x:auto }}
table {{ border-collapse:collapse; width:100%; font-size:.86rem }}
th,td {{ text-align:left; padding:6px 8px; border-bottom:1px solid #dce5ea }}
th {{ background:#f0f5f8 }}
@media(max-width:700px) {{ nav ul {{ columns:1 }} main {{ padding:10px }} }}
@media print {{ article {{ break-inside:avoid }} }}
</style>
<main>
<header><h1>Phase 2A · Synthetic bar-count review</h1>
<p>{len(cases)} hand-labelled examples · {escape(payload["fixture_version"])} ·
{escape(payload["specification"])}</p>
<p>Fictional prices. The expected results are proposed review oracles.
Candles and tables read the same numerical fixtures.
Times are seconds from the example's start. Spacing is by scheduled fixture slot,
so a scheduled closure appears as a clock jump in the table. A dashed wick position
marks a missing slot. An em dash in Structure means no expected event on that bar.
Entry outcomes are specified for the explicitly reviewed candidate rows only.
Where no override appears, the supplied context is effective and available at the first open.</p>
<small>{escape(defaults)}</small></header>
<nav aria-label="Examples"><ul>{links}</ul></nav>
{articles}
</main>
</html>
"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="check that the gallery is current")
    args = parser.parse_args()
    payload = json.loads((ROOT / "examples.json").read_text(encoding="utf-8"))
    rendered = render(payload)
    target = ROOT / "examples.html"
    if args.check:
        if target.read_text(encoding="utf-8") != rendered:
            raise SystemExit("Gallery does not match examples.json")
    else:
        target.write_text(rendered, encoding="utf-8")
    print(f"{len(payload['cases'])} synthetic examples validated and rendered")


if __name__ == "__main__":
    main()
