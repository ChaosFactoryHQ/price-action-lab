# Architecture

Use a modular Python package under `src/price_action_lab`. Research and simulation components should run independently of the dashboard. Keep provider, storage, and UI details at their respective boundaries.

Phase 0 creates the importable namespaces below. The table describes their planned responsibilities.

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

Parquet is the intended dataset format, with DuckDB for querying and Pandas and NumPy for transformations and numerical research. Plotly and Streamlit are the intended charting and dashboard tools. Phase 1 will establish concrete interfaces where ingestion and charting need them.
