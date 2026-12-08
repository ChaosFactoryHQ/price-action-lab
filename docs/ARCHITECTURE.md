# Architecture

Use a modular Python package under `src/price_action_lab`. Research and simulation components should run independently of the dashboard. Keep provider, storage, and UI details at their respective boundaries.

Phase 1 implements the first data, indicator, and dashboard interfaces. The table describes each component's responsibilities as the project grows.

| Component | Planned responsibility |
| --- | --- |
| `data` | Provider ingestion, OHLCV validation, session-aware aggregation, and dataset metadata |
| `indicators` | Causal calculations such as the 20-period EMA |
| `patterns` | Pattern detection from formally specified rules |
| `context` | Market structure, trend, and regime classification |
| `strategies` | Convert available observations into order intent |
| `backtesting` | Advance simulation time, process orders, model fills and costs, and record events |
| `risk` | Size positions and enforce exposure constraints |
| `analysis` | Compute performance statistics and uncertainty estimates |
| `dashboard` | Display charts and interact with replay through application interfaces |
| `research` | Run experiments and record inputs, configuration, and outcomes |
| `reporting` | Render recorded experiment results for review |

Ingestion will preserve provider provenance and normalize bar timestamps to UTC. The normalized contract should include instrument, timeframe, bar-close time, availability time, OHLCV, and adjustment policy. A bar may enter a calculation only when it is available. Session calendars govern aggregation and prevent overnight or holiday gaps from being treated as missing bars automatically.

Research orchestration will supply versioned observations and settings to the simulator. Strategies submit order intent, risk rules constrain it, and simulation owns order and fill state. Analysis and reporting consume recorded outputs. The dashboard reads the same data and results through component interfaces.

Phase 1 reads canonical CSV and Parquet, then persists bounded local snapshots as checksummed JSON with the schedule and provenance embedded. PyArrow supplies Parquet ingestion. The Streamlit app displays Plotly charts built from a cutoff-aware chart view. That view accepts externally supplied annotations with availability timestamps. See the [OHLCV contract](OHLCV_CONTRACT.md) for boundaries and data semantics. DuckDB remains an option for larger analytical datasets.
