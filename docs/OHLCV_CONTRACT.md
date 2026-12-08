# Historical OHLCV contract

A snapshot contains finalized one-minute bars for one instrument, one pricing policy, and one versioned exchange schedule. An instrument records its symbol, display name, quote currency, exchange code, and exchange IANA timezone. Symbols are scoped to their exchange. Use a distinct dataset ID for each independently versioned series.

## Canonical file schema

Supply the six data fields and an availability timestamp in a CSV header or Parquet columns. Files may be in any row or column order. The provider sorts bars by close and rejects duplicates, nulls, and unexpected columns.

| Column | Meaning and validation |
| --- | --- |
| `close_time` | End of the one-minute interval. An offset-qualified ISO 8601 datetime or a timezone-aware Arrow timestamp. Normalized to UTC and matched exactly to the session's minute grid. |
| `available_at` | Earliest time this exact version of the finalized values could have been observed. Same timestamp rules. At or after close and no later than snapshot retrieval. |
| `open`, `high`, `low`, `close` | Finite positive numbers in quote-currency units, with low ≤ open and close ≤ high and both prices inside the range. The initial contract covers positive-price series. |
| `volume` | Nonnegative whole-number count in the source's documented units. A reported zero is valid. A missing observation is absent from the file. |

For example, a fictional first bar closing at 14:31 UTC could be represented as follows.

```csv
close_time,available_at,open,high,low,close,volume
2024-03-08T14:31:00Z,2024-03-08T14:31:02Z,100,103,99,102,0
```

The caller supplies provenance with dataset ID, version, provider, source identifier, retrieval time, adjustment policy, and synthetic status. Record volume units, corporate-action convention, and vintage details in source documentation. Adjusted prices require adjustment notes and can only be queried at or after their snapshot retrieval time. For unadjusted data, providers must establish availability of the exact stored values, including revisions. Snapshot retrieval alone does not establish historical availability. Never infer availability from a candle timestamp if the provider cannot substantiate it. Use versioned snapshots to reproduce past results. A future real-data adapter must verify these guarantees before research use.

## Trading schedule and completeness

Provide an authoritative schedule and its source/version for an inclusive range of exchange-local trading dates. A date absent from this complete schedule is scheduled closed. A scheduled opening interval may comprise several ordered trading segments, with a break between them. Trading dates are labelled by the exchange-local date of the session's final close. A segment may start on the preceding day. Convert unambiguous local wall times using the exchange timezone. Supply explicit instants for ambiguous or nonexistent wall times. The persisted schedule records UTC boundaries, so later timezone database changes do not recalculate stored instants.

Each one-minute bar closes one minute after its interval opens. A segment includes minute ends after open through and including close. A missing expected minute is a data gap. Dates outside schedule coverage are unknown. Times in breaks and on explicitly covered closed dates do not produce expected bars. The provider rejects bars off the schedule or minute grid. The coverage report describes the snapshot as stored and must not be used as a historical signal.

Intraday aggregation restarts at each segment open. A trailing interval ending at a scheduled segment close is valid when every minute in that shorter interval is present. Daily bars combine all expected minutes across the session's segments, including when the session closes early. A candle is omitted if any expected minute is missing or unavailable at the requested cutoff. The published available time is the latest constituent availability. Aggregation uses first open, maximum high, minimum low, last close, and summed volume. No data gaps are filled.

## Storage and replay

Use `FileProvider(path).load(instrument, calendar, provenance)` to read canonical CSV or Parquet. `LocalStore(Path("data/historical")).save(dataset)` publishes an immutable JSON snapshot with a schema version and SHA-256 digest covering the bars and metadata. Each dataset ID/version has a distinct path. The store refuses to replace a version and validates the checksum on load. The dashboard discovers snapshots in that directory. Storage and aggregation operate on in-memory snapshots and are intended for bounded datasets.

Call `aggregate(dataset, timeframe, as_of=cutoff)` for the candles visible at a decision or replay cutoff. Call `dataset.require_research_snapshot(cutoff)` at research entry points to reject synthetic snapshots and hindsight-adjusted vintages. Instantiate a new view for each decision cutoff. A late observation can change what a later replay step knows about earlier bars. Preserve previously emitted decision records.

The EMA uses the arithmetic mean of the first 20 complete candles as its seed, then applies `EMA += (2 / 21) * (close - EMA)`. The first 19 outputs are absent. EMA runs in close order over the available complete candles, including candles before the visible chart range. It skips absent bars and continues across sessions without imputation. The chart view reports the latest input availability needed for each EMA value. Annotation inputs declare close and availability timestamps and are filtered at the same replay cutoff.

The dashboard assigns one display position to each scheduled candle close through the selected cutoff. Overnight closures, scheduled breaks, weekends, and holidays occupy no positions. Unavailable scheduled candles retain their positions and have visible markers. The display positions never leave the chart layer. Candle records, hover timestamps, storage, and research cutoffs retain their actual UTC instants.
