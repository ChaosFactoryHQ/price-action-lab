# Synthetic OHLCV fixtures

These hand-authored CSVs represent separate fictional instruments. They contain deterministic prices and non-negative integer volumes. Timestamps are UTC bar closes.

- `synthetic_ohlcv_1m.csv` contains consecutive one-minute bars with rising and falling closes.
- `synthetic_ohlcv_daily.csv` contains an opening gap, a weekend gap, and a flat zero-volume bar.

Use these fixtures for software tests. Market research requires sourced, versioned historical data.
