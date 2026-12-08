# Pattern definitions

The entries below define the inventory for formal specification. Each candidate needs explicit, causal rules and independent validation before research use.

The Phase 2B structural engine follows the amended [bar-counting specification](phase-2a/BAR_COUNTING.md). Phase 2A review material includes the [bar-counting transition specification](phase-2a/BAR_COUNTING.md), [synthetic candlestick examples](phase-2a/examples.html) with their [numerical fixtures](phase-2a/examples.json), and the [dashboard verification design](phase-2a/VERIFICATION_MODE.md). The original gallery is an archive. The [review pack](phase-2a/REVIEW_PACK.md) records the reviewed examples and Phase 2B amendments. Other pattern families remain unimplemented.

| Candidate | Specification work |
| --- | --- |
| H1–H4 and L1–L4 | Define directional attempts, counting start and reset rules, equal highs or lows, and inside and outside bar treatment |
| Signal and entry bars | Define signal confirmation, order eligibility, trigger timing, expiry, and invalidation |
| Higher highs, higher lows, lower highs, and lower lows | Define swing selection, confirmation delay, and equality handling |
| Trend and market context | Define inputs, lookback, thresholds, transitions, and indeterminate cases |
| Wedges | Define push selection, spacing, tolerance, and confirmation |
| Double tops and bottoms | Define swing pairing, tolerance, separation, and invalidation |
| Breakout pullbacks | Define the breakout level, confirmation, retest, and expiry |
| Major and minor trend reversals | Define the prior trend, structural change, confirmation, and classification criteria |

Each formal specification must record a version, required inputs, timestamp and availability rules, state transitions, parameter defaults, boundary behavior, and positive, negative, and ambiguous examples. Record the time a pattern becomes knowable separately from the time of any earlier bar it describes.

An independent reviewer should validate expected labels and timing using annotated fixtures and tests for partial histories, ties, gaps, and invalidations. Verify that extending the dataset cannot change signals already emitted for an earlier cutoff.
