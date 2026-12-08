# Price Action Lab

Price Action Lab is a Python project for investigating price action hypotheses inspired by Al Brooks's methodology. Its goals are reproducible historical research, backtesting, and trading simulation. Profitability is an empirical question for each hypothesis.

Phase 1 provides local historical data validation, session-aware aggregation, a causal 20-period EMA, and an interactive dashboard with two labelled synthetic datasets. See the [roadmap](docs/ROADMAP.md) for pattern detection, replay, and simulation milestones.

## Development

Use CPython 3.10.11. On Apple Silicon, run `python3 -c 'import platform; print(platform.machine())'` to confirm the interpreter reports `arm64` for native execution. From the repository root, create a local environment and install the pinned development tools from PyPI.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --index-url https://pypi.org/simple -r requirements-dev.txt
python -m pip install --no-build-isolation --no-index -e '.[dev]'
python -m pip check
python -m ruff check .
python -m ruff format --check .
python -m pytest
```

The foundation tests can also run with the standard library.

```sh
PYTHONPATH=src python3 -B -m unittest discover -s tests -v
```

## Historical dashboard

After dependency installation is approved, run these commands from the repository root with the existing `.venv`. The optional dashboard extra installs Streamlit and Plotly, plus PyArrow, Pandas, and NumPy. Install `.[parquet]` in place of `.[dashboard]` if you only need Parquet ingestion.

```sh
.venv/bin/python -m pip --isolated install --index-url https://pypi.org/simple --no-build-isolation -c requirements-dev.txt -e '.[dashboard]'
.venv/bin/python -m pip check
.venv/bin/python -m pytest -rs
.venv/bin/python -m streamlit run src/price_action_lab/dashboard/app.py --server.address 127.0.0.1 --browser.gatherUsageStats false
```

Open `http://127.0.0.1:8501`. Select an instrument, timeframe, and trading-date range. The chart opens near the latest 100 candles. Pan or use the range slider to browse earlier candles. Hover to inspect OHLCV and UTC timestamps. Closed periods take no horizontal space, while × markers identify scheduled candles that were unavailable at the snapshot cutoff.

Use **Draw line** and **Erase active shape** in the chart toolbar for trend lines. The **Drawings** menu adds horizontal levels and resets zoom and trend lines. Expand the sidebar for chart appearance and dataset details. Zoom and trend lines are kept in the current browser tab for the same instrument, timeframe, and date range. Local snapshots in `data/historical/` appear alongside the demo datasets.

See the [OHLCV contract](docs/OHLCV_CONTRACT.md) for the schema, import API, completeness rules, and replay cutoffs.

## Project documents

- [Vision](docs/VISION.md) and [roadmap](docs/ROADMAP.md)
- [Architecture](docs/ARCHITECTURE.md) and [decision record](docs/DECISIONS.md)
- [Pattern definitions](docs/PATTERN_DEFINITIONS.md) and [research methodology](docs/RESEARCH_METHODOLOGY.md)
- [Agent instructions](AGENTS.md) and [agent workflow](docs/AGENT_WORKFLOW.md)
