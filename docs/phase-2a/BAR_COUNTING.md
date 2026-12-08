# Bar-counting specification

**Phase 2B `bar-counting/0.2.0`.** The structural mechanics are provisionally approved with the Phase 2B amendments. The [review pack](REVIEW_PACK.md) records the independent review and amended cases. The [Phase 2A gallery](examples.html) and its [fixture source](examples.json) preserve the earlier review materials. The machine-readable Phase 2B expectations supersede that gallery for detector regression.

## Authority and scope

| Classification | Finding |
| --- | --- |
| **Brooks definition** | The first strict break above the preceding high within a bull flag or near the bottom of a trading range is H1. Within the same correction, a later lower high precedes the next strict upward break, H2. The sequence extends to H3 and H4. The low sequence mirrors this within a bear flag or near the top of a trading range, using a higher low between attempts. [Official glossary, High and Low 1–4](https://www.brookstradingcourse.com/price-action-trading-terms-glossary/) |
| **Brooks definition** | The chapter abstract describes a one-tick extension, continuation of the correction between attempts, and the possibility of larger corrections reaching H3/H4. These are price-structure labels. Neither a filled H1 order nor a realized H1 loss is a prerequisite for H2. [Wiley public abstract, chapter 17](https://onlinelibrary.wiley.com/doi/10.1002/9781119202608.ch17) |
| **Brooks definition** | The glossary distinguishes a setup's final signal bar and the bar in which an entry is made. Its signal-bar definition is retrospective when there is a fill. The proposed data model names a **candidate signal bar** before a fill is known and keeps that bar separate from the counted attempt and executable trigger. [Official glossary, Setup, Signal bar, and Entry bar](https://www.brookstradingcourse.com/price-action-trading-terms-glossary/) |
| **Brooks definition** | The glossary uses inclusive containment for inside bars and inclusive outward bounds with at least one strict extension for outside bars. It separately describes outside-up and outside-down bodies and an opening beyond a prior range. Count comparisons use the full highs and lows, including wicks. Body colour describes the candle and has no role in the proposed count. [Official glossary, Inside bar, Outside bar, and Gap](https://www.brookstradingcourse.com/price-action-trading-terms-glossary/) |
| **Interpretation still open** | The public definitions bound the count to the same correction, but give no universal test for when a new directional leg has started. Brooks's public webinar uses contextual evidence such as overlap, pullback depth, breakout and follow-through to distinguish legs in ranges from trends. This supports treating context and new-leg recognition as separate inputs. It does not substantiate a universal close-through-anchor rule, session reset, or stop-at-four rule. [Brooks public webinar, slides 16–20](https://www.brookstradingcourse.com/wp-content/uploads/2016/05/Al-Brooks-Webinar-Distinguishing-Strong-Legs-TR-vs-Trends-May-3-2016.pdf#page=17) |

This review uses public first-party material and the publisher's public abstract. It does not rely on forum replies, unofficial scans, or material behind a course or publisher login. The [official course index](https://www.brookstradingcourse.com/trade-price-action/) identifies relevant lessons for future authorized review. Its titles alone do not settle the unresolved policies below.

## Inputs and outputs

- A series is scoped to dataset ID/version and checksum, instrument, timeframe, calendar version, context source/version, and policy version. Use finalized canonical OHLC and actual UTC schedule boundaries, including segment opens and shortened closes. Chart coordinates are for rendering.
- Track scheduled slots, actual bar close, and exact-value availability. Supply explicit context events with `effective_from`, `available_at`, direction, correction ID, and cause. Allowed qualified contexts are `bull_pullback` and `range_bottom` for H, and `bear_pullback` and `range_top` for L. Neutral/unknown context gives no count. A context that becomes available during a bar cannot qualify that bar. Conflicting same-slot contexts for the same correction are unqualified pending resolution. The counter does not infer trends, range boundaries, or nested corrections.
- **Candidate** identifies the immediately preceding usable candle when armed. It carries context, direction, the trigger threshold, its readiness, and policy-derived validity. **Confirmed attempt** records the observed structural H/L number on the bar that broke the prior extreme. **Entry trigger** records whether evidence establishes a threshold touch while a candidate was eligible. **Trade outcome**, including fill, adverse/favourable movement and P&L, belongs to downstream execution. No outcome feeds back into the count.
- An attempt carries the correction ID, context ID, side, unrestricted raw ordinal, candidate and attempt slot IDs, observation revision, attempt close, event availability, and availability quality. The detection envelope carries dataset, instrument, timeframe, calendar, context, availability-source, detector and policy metadata. Successive attempts in a correction retain the previous attempt's slot and ordinal, both thresholds and observed extremes, interval in scheduled bars, elapsed UTC time and signed current-minus-previous price deltas. Separate statuses include `ambiguous`, `gap_pending`, `data_gap`, `expired`, `late`, and `reset`, with machine-readable reasons. An executable trigger is still an observation confirmed from finalized OHLC. It makes no claim about a fill or a trade signal sent at the observed crossing.

## Range relationships and gaps

For bars `p` and `b`, use full extrema, with equality evaluated on the declared tick grid when available. Synthetic examples use one-unit ticks. An instrument without a verified tick grid can produce structural strict-comparison labels, but cannot produce a tick-denominated trigger in this profile. Reject off-grid inputs where a grid is declared and use a versioned price precision policy rather than an implicit floating-point tolerance.

| Relationship | Definition and effect |
| --- | --- |
| Identical range | `b.H = p.H` and `b.L = p.L`. It is an inside tie. It neither triggers nor rearms. |
| Inside | `b.H ≤ p.H` and `b.L ≥ p.L`. It cannot trigger. A strict lower high can rearm H and a strict higher low can rearm L. It becomes the next comparison bar. |
| Outside | `b.H ≥ p.H` and `b.L ≤ p.L`, at least one strict. Strict extension on just one side gives a directional comparison for that side. If both extend strictly, preserve the observed geometry and flag the count as ambiguous in the draft profile. Candle colour and the closing position cannot recover the order of the extremes. |
| Other | Apply the direction-specific strict comparison with the immediately preceding usable bar in the same eligible run. The opposite extreme and body colour cannot independently increment the count. |
| Opening price gap | `b.O > p.H` or `b.O < p.L`. Record it independently of pattern status. It gives the first observed price but does not imply trading through skipped prices. A qualifying gap can be a structural attempt and, for an eligible candidate, an opening trigger observation. |
| Scheduled closure | No bar is expected across a holiday, weekend, or scheduled break. Carry or reset only according to the declared session policy. |
| Unexpected missing slot | A scheduled candle is unavailable. Treat it as pending until a declared resolution or deadline. A confirmed gap resets the comparison, so bars on opposite sides of it are never treated as neighbours. |

## Structural state transitions

Run one state per qualified correction and direction in a single series. `U` is unqualified, `R(n)` is armed after `n` attempts, `W(n)` is waiting to rearm, `A` denotes the suspended correction after ambiguity, and `P(state)` means an earlier scheduled slot blocks progression. State includes the immediately preceding reliable bar. H breaks on `b.H > p.H` and rearms on `b.H < p.H`. L mirrors these comparisons. A body colour, realized loss, or filled order does not affect the count.

| Priority | From | Condition | Output and transition |
| --- | --- | --- | --- |
| S1 | Any | Later scheduled evidence is received while an earlier slot is unresolved | Emit one pending diagnostic keyed to the blocked slot and hold the contiguous prefix. |
| S2 | `P(state)` | Earlier candle arrives before a terminal gap | Consume the newly resolvable prefix in slot order. Its events cannot be available before the receipt that unblocked them. |
| S3 | Any | A session reset, explicit correction-boundary event, qualification loss/conflict, or terminal gap applies | Keep session, market-structure, and data-quality events with distinct reasons. With concurrent independent conditions emit all reasons in that order. A fresh qualification accompanying a session change alone is not a second market reset. Cancel pending candidates and discard the comparison run. A data gap is not evidence of a market turn. |
| S4 | `U`, `A` | A fresh, qualified correction is effective and available by the open of a usable bar | Seed the reference, enter `R(0)`, and record the candidate for the next slot. No attempt on the seed. A suspended or reset correction ID cannot be reused. |
| S5 | `R(n)`, `W(n)` | Both prior extremes broken strictly | Preserve separate eligible threshold evidence. Emit ambiguity with reference and observed high/low and suspend the correction. No ordinary numbered label. |
| S6 | `R(n)` | Strict directional break without dual-strict ambiguity | Emit raw attempt `n+1`, and move to `W(n+1)` at any ordinal. Only ordinals 1–4 receive standard labels. An explicit extended overlay can display the raw ordinal using H/L shorthand. |
| S7 | `W(n)` | Strict rearm comparison | Enter `R(n)`. This bar can be the next candidate. |
| S8 | `R(n)`, `W(n)` | Any other usable bar | Keep state, update the reference and, if armed, record a candidate. An equal comparison cannot rearm or increment. |
| S9 | Qualified bar, including an ambiguous one | Optional anchor policy enabled and close strictly crosses the prequalified anchor | Record a market-structure anchor reset **after** retaining structural/ambiguity and entry events on that bar. Clear the run and cancel any surviving candidates. This bar cannot seed a successor correction. |

Open-side boundaries apply before comparisons. A close-dependent boundary cannot cancel evidence on the same bar. Anchor equality and wick-only penetration are insufficient for this policy. **Automatic anchor resets are disabled by default.** Initial context comes from versioned external qualification and correction-boundary records. Same-effective-time conflicting qualifications are unqualified until a later explicit resolution. An equivalent refresh of a live qualification keeps the existing count. Intraday counting may carry or reset by configured session ID. The baseline carries across scheduled closures and breaks.

The output records each reset's effective slot time separately from its knowledge time. A finalized bar's opening price may establish ordering within that bar, but the observation is only published when the finalized inputs are available. See BC-30, BC-59–BC-61 for the amended precedence.

## Candidate validity and delayed bars

Maintain the entry evidence as a separate record with its own eligibility and reasons. Candidate readiness is the latest knowledge time of the signal bar, context, and prior processed state, plus the configured processing delay. Unknown processing delay stays unknown. Measured, assumed and unknown observation/context availability remain distinct, and the worst quality of a candidate's required inputs is retained. On the synthetic one-tick grid use `signal.H + 1` for H and `signal.L − 1` for L. Baseline candidate invalidation is disabled. The optional opposite-extreme rule invalidates a long candidate at or below its signal low or a short candidate at or above its signal high. Separately, a declared boundary or invalidation known before the eligible open cancels the candidate.

| Priority | Candidate condition | Outcome |
| --- | --- | --- |
| E1 | Scheduled eligibility boundary or required context known by open fails | Cancel. No trigger. |
| E2 | Required readiness is unknown, availability is unverified, readiness falls after the open, or an equal-time order is unverified | Record `unverified_availability`, `late`, or `ordering_unknown`. Preserve observed threshold contact and any valid structural count. If no usable tick threshold exists, record `no_tick`. |
| E3 | Eligible bar opens at or beyond a trigger, or opens at or beyond invalidation | Record whichever event is already established at the open. Where an opening trigger is established, subsequent adverse movement does not negate that trigger. Any later outcome is separate. |
| E4 | Eligible bar opens between levels and touches trigger and invalidation | `ambiguous_trigger`. Withhold an executable trigger unless finer approved point-in-time evidence resolves ordering. |
| E5 | Eligible bar only touches trigger, only touches invalidation, or reaches neither | Respectively record `trigger`, `invalidated`, or `expired` at the end of the eligibility window. With baseline invalidation disabled there is no invalidation level to test. |

If a structural outside bar is ambiguous, the structural attempt can remain unnumbered even when an already-live candidate has an opening trigger established by E3. Raw classification and entry evidence remain distinct. Retrospective annotations may describe the attempt bar after both inputs arrive. They must be marked as later-known and carry the actual event availability. A daily or intraday candle's next scheduled open can equal the preceding close. Equality is eligible in the fixtures because they explicitly declare readiness first. Production defaults provide neither equal-time ordering nor zero processing latency. Explicit measured readiness exactly at the open requires provider-supported ordering. Assumed availability may be enabled only as a named research choice and is tagged on the emitted evidence. Even a small positive delay often makes the immediate next contiguous bar ineligible.

Proposed baseline **next scheduled slot** expires at that slot's close and does not slide around missing data, closures, or delayed arrival. A scheduled closure contains no slots. Study **first later eligible slot** only as a separately versioned variant. The fixture variant permits at most a second scheduled slot and requires all skipped price/invalidity evidence to be available by the later opening. Withdraw the original candidate if an earlier slot already crossed the threshold, hit invalidation, broke context, or had unresolvable data. A later trigger may refer to an older candidate and need not share the later candle's immediately preceding structural reference. Neither profile treats a retrospectively located price crossing as an order that was executable earlier.

## Replay and revision safeguards

Structural calculations process a contiguous scheduled prefix as known at each cutoff. If a newer candle arrives before its predecessor, hold the comparison under S1 instead of skipping the predecessor. For a live-style replay, gap declarations come from versioned availability events or a predeclared lateness deadline. Snapshot coverage is never a historical decision input. A finalized observation wins a tie with its terminal gap declaration. Otherwise the first received exact observation or terminal gap is authoritative for this run. Later revisions and arrivals after terminal gaps produce diagnostics. Exact redelivery is idempotent; conflicting records for a revision or simultaneous first revisions are invalid. Corrections can be studied in a superseding dataset/run with defensible knowledge times. Previous emitted records stay immutable. A context must be effective and known by a slot's open. Boundaries are published as slots are consumed, even if their effective time is earlier.

Every event's `available_at` is at least the maximum availability of all inputs used. Hold future-known classifications out of earlier chart replay. Acceptance will require cutoff/prefix invariance, independently reviewed expected labels, and separate reporting of structural counts, estimated eligibility, and unresolved events. Use chronological splits and log all policy trials before any market research.

## Policy decisions and open questions

| Topic | Draft fixture profile | Before approval |
| --- | --- | --- |
| New trend leg / impulse anchor | Use explicit versioned qualification and invalidation events. Optional `anchor_close_through` resolves H only on close above a prequalified impulse high and L only below an impulse low. | Confirm how Brooks's leg examples handle equality, wick penetration, follow-through, and nested pullbacks. Do not infer market context or use anchor resets unless the research policy explicitly enables them. |
| Session boundaries | `carry` unless configured `reset` for an intraday schedule; daily carries across scheduled closures. | Compare carry with reset under an independently specified venue session. Determine whether evening/day boundaries and market-specific breaks should be separate study parameters. |
| After four | Retain all raw ordinals and continue candidate evaluation. Standard labels stop at 4; an optional extended overlay exposes the raw count. | The public nomenclature does not establish canonical H5/L5 names. The extended overlay is a project display policy. |
| Inside / outside | Inside bars update references. Dual-strict outside bars suspend the structural count. One-sided ties remain directionally comparable. | Review alternative outside policies against authorized annotated examples and any available finer data. Establish independent reviewer agreement for sequences where a reset is discretionary. |
| Directional context in ranges | Supply bottom/top eligibility explicitly. Neutral or conflicting context is unqualified. | Define how to place range boundaries and decide proximity causally. Decide whether different simultaneous nested corrections merit separate context IDs in future. |
| Candidate / execution timing | Baseline one next scheduled slot, with equality only when ordered; optional two-slot study as above. | Choose an operational processing delay and tie ordering, test measured latency, and decide whether to allow delayed or same-bar eligibility with approved finer data. Approve the optional invalidation policy and gaps at open independently of fill modelling. Decide whether overlapping candidates in the two-slot variant should remain distinct research observations or follow an explicit order-priority rule. |
| Missing data and late arrival | Explicit gap assertion or a versioned predeclared deadline. | Set deadlines by provider and timeframe, define how snapshot revisions map to retrospective results, and evaluate missingness and truncation sensitivity. |

## Phase 2B engine interface and research limits

`price_action_lab.patterns.bar_counting.detect` consumes one ordered tuple of `Slot` records, finalized
`Observation` records, versioned `Context` records, optional explicit `Gap` declarations, a policy
and an `as_of` UTC cutoff. `calendar_slots(calendar, timeframe)` uses Phase 1 scheduled windows,
including segment openings and shortened bins. A live-style caller supplies a gap when its
provider-specific deadline or authoritative diagnosis establishes the absence. The detector does
not infer gaps from a completed snapshot.

Where exact historical availability is unknown, supply an explicitly conservative receipt
time. A supplied receipt never moves an observation earlier than its recorded bar availability.
Structural results can still be produced after receipt and are tagged with availability quality.
No genuine historical executability is implied by unverified or assumed inputs. Use a distinct
policy and report assumed evidence separately when opting in. The two-slot variant has a
separate versioned window identifier and may emit separate evidence for overlapping candidates.
Order priority and execution are outside the detector.

The detector returns frozen event records for a single feed. Persist the detection envelope and
events together to preserve the dataset and policy identity. A later run can extend the cutoff
without mutating the earlier event prefix. This implementation rebuilds the prefix from inputs
on each call. It has no incremental persisted checkpoint. Concurrent or nested context models,
provider deadlines, market-context inference, wedges, double tops and bottoms, and execution
simulation are outside Phase 2B.

`Ambiguity` never receives a numbered label. The explicit ambiguity-research opt-in allows
analysis of flagged ambiguous events in a separate cohort. It does not infer the order of
intrabar prices or generate numbered attempts.

[Regression expectations](../../tests/fixtures/bar_counting_reviewed.json) preserve provenance
and review status for all 58 independently reviewed cases. BC-17 and BC-18 retain the fifth raw
attempt; BC-30 retains L2, eligible trigger evidence, and the close-through reset; BC-31 identifies
a data-quality reset. BC-59–BC-61 are supplementary, separately marked amendment cases.
