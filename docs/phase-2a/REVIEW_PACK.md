# Price Action Lab Phase 2A independent review pack

**Phase 2B amendments.** This pack preserves the 58 independently reviewed synthetic examples, records preliminary findings, and reflects the amended `bar-counting/0.2.0` rules and three supplementary cases. All prices and schedules are synthetic. Structural mechanics are provisionally accepted subject to these amendments. No annotations imply a trade outcome.

## Independent review instructions

Review the definitions and derive labels from the OHLC and context before comparing them with the expected columns. For each disagreement, identify the example and bar, then distinguish a structural classification error, an eligibility or timing disagreement, a context disagreement, or an unresolved policy. Assess both H and L sides without using candle colour as a condition. Use only the evidence available by each specified cutoff. No actual fills, fees, exits, or trade P&L are present.

## Preliminary findings and their effect on this draft

| Example | Finding | Effect on this review |
| --- | --- | --- |
| BC-01, BC-02, BC-03 | Accepted under their supplied context. | Preserve those expected labels. The finding does not approve automatic context recognition. |
| BC-17 | Accepted through H4. Subsequent raw attempt counts should be retained rather than discarded. | Preserve the original capped fixture result for comparison. Recommend continuing raw ordinals through B10 and later attempts, with standard display labels limited to H1–H4 or L1–L4. |
| BC-24 | Accepted as a conservative outside-bar ambiguity policy. | Preserve suspension and explicit requalification. Optional alternatives require separate approval. |
| BC-31 | Accepted provided a data-quality reset is distinguished from a market-structure reset. | Label B3 as a data-quality reset. It prevents cross-gap comparisons but does not identify a new market leg. |

These preliminary findings do not approve the complete specification, candidate and entry policies, contextual qualification, or extended labels.

## Authority and scope

| Classification | Finding |
| --- | --- |
| **Brooks definition** | The first strict break above the preceding high within a bull flag or near the bottom of a trading range is H1. Within the same correction, a later lower high precedes the next strict upward break, H2. The sequence extends to H3 and H4. The low sequence mirrors this within a bear flag or near the top of a trading range, using a higher low between attempts. [Official glossary, High and Low 1–4](https://www.brookstradingcourse.com/price-action-trading-terms-glossary/) |
| **Brooks definition and structural inference** | The chapter abstract describes a one-tick extension, continuation of the correction between attempts, and the possibility of larger corrections reaching H3/H4. These are price-structure labels. Neither a filled H1 order nor a realized H1 loss is a prerequisite for H2. [Wiley public abstract, chapter 17](https://onlinelibrary.wiley.com/doi/10.1002/9781119202608.ch17) |
| **Brooks definition** | The glossary distinguishes a setup's final signal bar and the bar in which an entry is made. Its signal-bar definition is retrospective when there is a fill. The proposed data model names a **candidate signal bar** before a fill is known and keeps that bar separate from the counted attempt and executable trigger. [Official glossary, Setup, Signal bar, and Entry bar](https://www.brookstradingcourse.com/price-action-trading-terms-glossary/) |
| **Brooks definition** | The glossary uses inclusive containment for inside bars and inclusive outward bounds with at least one strict extension for outside bars. It separately describes outside-up and outside-down bodies and an opening beyond a prior range. Count comparisons use the full highs and lows, including wicks. Body colour describes the candle and has no role in the proposed count. An authored market commentary illustrates a Low 2 candidate signal for the next week and distinguishes it from the earlier L1. This supports keeping candidate and attempt locations separate. [Brooks public market commentary](https://www.brookstradingcourse.com/analysis/emini-closing-high-decade-opening-low/) [Official glossary, Inside bar, Outside bar, and Gap](https://www.brookstradingcourse.com/price-action-trading-terms-glossary/) |
| **Interpretation still open** | The public definitions bound the count to the same correction, but give no universal test for when a new directional leg has started. Brooks's public webinar uses contextual evidence such as overlap, pullback depth, breakout and follow-through to distinguish legs in ranges from trends. This supports treating context and new-leg recognition as separate inputs. It does not substantiate a universal close-through-anchor rule, session reset, or stop-at-four rule. [Brooks public webinar, slides 16–20](https://www.brookstradingcourse.com/wp-content/uploads/2016/05/Al-Brooks-Webinar-Distinguishing-Strong-Legs-TR-vs-Trends-May-3-2016.pdf#page=17) |

This review uses public first-party material and the publisher's public abstract. It does not rely on forum replies, unofficial scans, or material behind a course or publisher login. The [official course index](https://www.brookstradingcourse.com/trade-price-action/) identifies relevant lessons for future authorized review. Its titles alone do not settle the unresolved policies below.

## Inputs and outputs

- A series is scoped to dataset ID/version and checksum, instrument, timeframe, calendar version, context source/version, and policy version. Use finalized canonical OHLC and actual UTC schedule boundaries, including segment opens and shortened closes. Chart coordinates are for rendering.
- Track scheduled slots, actual bar close, and exact-value availability. Supply explicit context events with `effective_from`, `available_at`, direction, correction ID, and cause. Allowed qualified contexts are `bull_pullback` and `range_bottom` for H, and `bear_pullback` and `range_top` for L. Neutral/unknown context gives no count. A context that becomes available during a bar cannot qualify that bar. Conflicting same-slot contexts for the same correction are unqualified pending resolution. The counter does not infer trends, range boundaries, or nested corrections.
- **Candidate** identifies the immediately preceding usable candle when armed. It carries context, direction, the trigger threshold, its readiness, and policy-derived validity. **Confirmed attempt** records the observed structural H/L number on the bar that broke the prior extreme. **Entry trigger** records whether evidence establishes a threshold touch while a candidate was eligible. **Trade outcome**, including fill, adverse/favourable movement and P&L, belongs to downstream execution. No outcome feeds back into the count.
- A numbered event carries the correction ID, side, ordinal, signal/reference and attempt bar IDs, attempt close, event availability, qualification and version IDs. Separate statuses include `ambiguous`, `gap_pending`, `data_gap`, `expired`, `late`, and `reset`, with machine-readable reasons. An executable trigger is still an observation confirmed from finalized OHLC. It makes no claim about a fill or a trade signal sent at the observed crossing.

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

## Fixture conventions

All prices are fictional and use a one-unit tick. Bars are 60-second slots from relative time zero. Each row supplies the full open, high, low, and close. `Ready` is that candle's observation time, before any additional context or prior-state dependencies. The supplied starting context is available before any opening processing unless overridden. A schedule jump marked as a break or new session adds no observed candle. A scheduled slot with missing values is unobserved, not a zero-range candle.

Default policies for these examples are session carry, no anchor close-through test, conservative outside suspension, a one-slot candidate window, no candidate invalidation, and zero processing buffer. At equal timestamps the fixture assumes readiness is ordered first unless the case says otherwise. BC-01–BC-42 preserve the original cap profile except where specified, with proposed raw-reader results shown alongside the legacy cap for BC-17 and BC-18. BC-43–BC-58 retain raw ordinals. The Phase 2B engine retains raw ordinals in all runs. The three supplementary amendment cases use the same fixture timing unless stated otherwise. Each numbered classification names its structural reference or candidate and the bar that touches the threshold. An eligible trigger observation identifies the trigger bar under the fixture assumptions. An explicitly late, unknown, or ambiguous touch supplies no eligible trigger bar. A dash means no structural event or no entry assertion, as applicable. Explicit entry expectations are shown where eligibility is part of the case. A threshold touch permits an entry-trigger observation only if the policy and availability conditions hold. Actual trade outcomes remain unspecified throughout.

## Original synthetic examples BC-01–BC-42

### BC-01 · First high attempt in a bull pullback

**Context:** `bull_pullback`. **Policies:** baseline.

| Bar | Slot (s) | Ready (s) | O | H | L | C | Expected structure | Candidate / entry evidence | Input event |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- | --- | --- |
| B1 | 0–60 | 60 | 9 | 10 | 7 | 8 | — | — | — |
| B2 | 60–120 | 120 | 9 | 11 | 8 | 10 | H1 | B1 candidate at 11; B2 eligible trigger observation | — |

**Reasoning.** B1 seeds the comparison. B2 trades one tick above the entire B1 range high.

**Explicit entry expectation.** B1 candidate → B2 trigger; eligible on exact open-time readiness under ordered equality.

### BC-02 · First low attempt in a bear pullback

**Context:** `bear_pullback`. **Policies:** baseline.

| Bar | Slot (s) | Ready (s) | O | H | L | C | Expected structure | Candidate / entry evidence | Input event |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- | --- | --- |
| B1 | 0–60 | 60 | 9 | 10 | 7 | 8 | — | — | — |
| B2 | 60–120 | 120 | 9 | 10 | 6 | 7 | L1 | B1 candidate at 6; B2 eligible trigger observation | — |

**Reasoning.** B2 trades below the B1 wick low.

**Explicit entry expectation.** B1 candidate → B2 trigger; threshold 6.

### BC-03 · High count at range bottom

**Context:** `range_bottom`. **Policies:** baseline.

| Bar | Slot (s) | Ready (s) | O | H | L | C | Expected structure | Candidate / entry evidence | Input event |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- | --- | --- |
| B1 | 0–60 | 60 | 9 | 10 | 7 | 8 | — | — | — |
| B2 | 60–120 | 120 | 9 | 11 | 8 | 10 | H1 | B1 candidate at 11; B2 eligible trigger observation | — |

**Reasoning.** Qualified range location is supplied separately from the OHLC comparison.

### BC-04 · Low count at range top

**Context:** `range_top`. **Policies:** baseline.

| Bar | Slot (s) | Ready (s) | O | H | L | C | Expected structure | Candidate / entry evidence | Input event |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- | --- | --- |
| B1 | 0–60 | 60 | 9 | 10 | 7 | 8 | — | — | — |
| B2 | 60–120 | 120 | 9 | 10 | 6 | 7 | L1 | B1 candidate at 6; B2 eligible trigger observation | — |

**Reasoning.** Qualified range location is supplied separately from the OHLC comparison.

### BC-05 · Range middle does not qualify

**Context:** `neutral`. **Policies:** baseline.

| Bar | Slot (s) | Ready (s) | O | H | L | C | Expected structure | Candidate / entry evidence | Input event |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- | --- | --- |
| B1 | 0–60 | 60 | 9 | 10 | 7 | 8 | — | — | — |
| B2 | 60–120 | 120 | 9 | 11 | 8 | 10 | — | — | — |
| B3 | 120–180 | 180 | 9 | 10 | 6 | 7 | — | — | — |

**Reasoning.** The same geometric extension occurs without a qualified correction.

### BC-06 · Bear-coloured candle can be H1

**Context:** `bull_pullback`. **Policies:** baseline.

| Bar | Slot (s) | Ready (s) | O | H | L | C | Expected structure | Candidate / entry evidence | Input event |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- | --- | --- |
| B1 | 0–60 | 60 | 9 | 10 | 7 | 8 | — | — | — |
| B2 | 60–120 | 120 | 10 | 11 | 8 | 9 | H1 | B1 candidate at 11; B2 eligible trigger observation | — |

**Reasoning.** Close is below open, but the wick crosses the reference high.

### BC-07 · Bull-coloured candle can be L1

**Context:** `bear_pullback`. **Policies:** baseline.

| Bar | Slot (s) | Ready (s) | O | H | L | C | Expected structure | Candidate / entry evidence | Input event |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- | --- | --- |
| B1 | 0–60 | 60 | 9 | 10 | 7 | 8 | — | — | — |
| B2 | 60–120 | 120 | 7 | 10 | 6 | 9 | L1 | B1 candidate at 6; B2 eligible trigger observation | — |

**Reasoning.** Close is above open, but the wick crosses the reference low.

### BC-08 · Body break stays below reference wick

**Context:** `bull_pullback`. **Policies:** baseline.

| Bar | Slot (s) | Ready (s) | O | H | L | C | Expected structure | Candidate / entry evidence | Input event |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- | --- | --- |
| B1 | 0–60 | 60 | 9 | 12 | 7 | 8 | — | — | — |
| B2 | 60–120 | 120 | 9 | 11 | 8 | 10 | — | — | — |

**Reasoning.** The B2 body exceeds B1's body high while B2's complete high stays below 12.

### BC-09 · Equal high never increments H

**Context:** `bull_pullback`. **Policies:** baseline.

| Bar | Slot (s) | Ready (s) | O | H | L | C | Expected structure | Candidate / entry evidence | Input event |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- | --- | --- |
| B1 | 0–60 | 60 | 9 | 10 | 7 | 8 | — | — | — |
| B2 | 60–120 | 120 | 9 | 10 | 8 | 10 | — | — | — |
| B3 | 120–180 | 180 | 9 | 11 | 8 | 10 | H1 | B2 candidate at 11; B3 eligible trigger observation | — |

**Reasoning.** B2 ties the high and becomes the comparator; B3 is the first strict break.

### BC-10 · Equal low never increments L

**Context:** `bear_pullback`. **Policies:** baseline.

| Bar | Slot (s) | Ready (s) | O | H | L | C | Expected structure | Candidate / entry evidence | Input event |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- | --- | --- |
| B1 | 0–60 | 60 | 9 | 10 | 7 | 8 | — | — | — |
| B2 | 60–120 | 120 | 8 | 10 | 7 | 8 | — | — | — |
| B3 | 120–180 | 180 | 9 | 10 | 6 | 7 | L1 | B2 candidate at 6; B3 eligible trigger observation | — |

**Reasoning.** B2 ties the low and becomes the comparator; B3 is outside on the low side alone.

### BC-11 · Identical range never rearms

**Context:** `bull_pullback`. **Policies:** baseline.

| Bar | Slot (s) | Ready (s) | O | H | L | C | Expected structure | Candidate / entry evidence | Input event |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- | --- | --- |
| B1 | 0–60 | 60 | 9 | 10 | 7 | 8 | — | — | — |
| B2 | 60–120 | 120 | 9 | 11 | 8 | 10 | H1 | B1 candidate at 11; B2 eligible trigger observation | — |
| B3 | 120–180 | 180 | 10 | 11 | 8 | 9 | — | — | — |
| B4 | 180–240 | 240 | 10 | 12 | 9 | 11 | — | — | — |

**Reasoning.** B3's different body does not matter. Its wick range is unchanged, so B4 is not H2.

### BC-12 · Inside bar rearms the high count

**Context:** `bull_pullback`. **Policies:** baseline.

| Bar | Slot (s) | Ready (s) | O | H | L | C | Expected structure | Candidate / entry evidence | Input event |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- | --- | --- |
| B1 | 0–60 | 60 | 9 | 10 | 7 | 8 | — | — | — |
| B2 | 60–120 | 120 | 9 | 11 | 8 | 10 | H1 | B1 candidate at 11; B2 eligible trigger observation | — |
| B3 | 120–180 | 180 | 9 | 10 | 9 | 9 | — | — | — |
| B4 | 180–240 | 240 | 9 | 11 | 9 | 10 | H2 | B3 candidate at 11; B4 eligible trigger observation | — |

**Reasoning.** B3's strict lower high rearms H. B4 ties B3's low and breaks its high.

### BC-13 · Inside bar rearms the low count

**Context:** `bear_pullback`. **Policies:** baseline.

| Bar | Slot (s) | Ready (s) | O | H | L | C | Expected structure | Candidate / entry evidence | Input event |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- | --- | --- |
| B1 | 0–60 | 60 | 9 | 10 | 7 | 8 | — | — | — |
| B2 | 60–120 | 120 | 9 | 10 | 6 | 7 | L1 | B1 candidate at 6; B2 eligible trigger observation | — |
| B3 | 120–180 | 180 | 8 | 9 | 7 | 8 | — | — | — |
| B4 | 180–240 | 240 | 8 | 9 | 6 | 7 | L2 | B3 candidate at 6; B4 eligible trigger observation | — |

**Reasoning.** B3's higher low rearms L. B4 ties B3's high and breaks its low.

### BC-14 · Consecutive higher highs count once

**Context:** `bull_pullback`. **Policies:** baseline.

| Bar | Slot (s) | Ready (s) | O | H | L | C | Expected structure | Candidate / entry evidence | Input event |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- | --- | --- |
| B1 | 0–60 | 60 | 9 | 10 | 7 | 8 | — | — | — |
| B2 | 60–120 | 120 | 9 | 11 | 8 | 10 | H1 | B1 candidate at 11; B2 eligible trigger observation | — |
| B3 | 120–180 | 180 | 10 | 12 | 9 | 11 | — | — | — |
| B4 | 180–240 | 240 | 11 | 13 | 10 | 12 | — | — | — |

**Reasoning.** There is no lower high after H1.

### BC-15 · Consecutive lower lows count once

**Context:** `bear_pullback`. **Policies:** baseline.

| Bar | Slot (s) | Ready (s) | O | H | L | C | Expected structure | Candidate / entry evidence | Input event |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- | --- | --- |
| B1 | 0–60 | 60 | 9 | 10 | 7 | 8 | — | — | — |
| B2 | 60–120 | 120 | 9 | 10 | 6 | 7 | L1 | B1 candidate at 6; B2 eligible trigger observation | — |
| B3 | 120–180 | 180 | 8 | 9 | 5 | 6 | — | — | — |
| B4 | 180–240 | 240 | 7 | 8 | 4 | 5 | — | — | — |

**Reasoning.** There is no higher low after L1.

### BC-16 · H2 needs no H1 fill or loss

**Context:** `bull_pullback`. **Policies:** baseline.

| Bar | Slot (s) | Ready (s) | O | H | L | C | Expected structure | Candidate / entry evidence | Input event |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- | --- | --- |
| B1 | 0–60 | 75 | 9 | 10 | 7 | 8 | — | — | — |
| B2 | 60–120 | 120 | 9 | 11 | 8 | 10 | H1 | B1 candidate at 11; B2 threshold touch; too late for this slot | — |
| B3 | 120–180 | 180 | 9 | 10 | 8 | 9 | — | — | — |
| B4 | 180–240 | 240 | 9 | 11 | 8 | 10 | H2 | B3 candidate at 11; B4 eligible trigger observation | — |

**Reasoning.** A late B1 candidate cannot trigger in B2. B3 rearms the structural count anyway.

**Explicit entry expectation.** B1 candidate → late for B2; no eligible trigger.

### BC-17 · H1 through H4 reach optional exhaustion

**Context:** `bull_pullback`. **Policies:** baseline.

| Bar | Slot (s) | Ready (s) | O | H | L | C | Expected structure | Candidate / entry evidence | Input event |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- | --- | --- |
| B1 | 0–60 | 60 | 9 | 10 | 7 | 8 | — | — | — |
| B2 | 60–120 | 120 | 9 | 11 | 8 | 10 | H1 | B1 candidate at 11; B2 eligible trigger observation | — |
| B3 | 120–180 | 180 | 9 | 10 | 8 | 9 | — | — | — |
| B4 | 180–240 | 240 | 9 | 11 | 8 | 10 | H2 | B3 candidate at 11; B4 eligible trigger observation | — |
| B5 | 240–300 | 300 | 9 | 10 | 8 | 9 | — | — | — |
| B6 | 300–360 | 360 | 9 | 11 | 8 | 10 | H3 | B5 candidate at 11; B6 eligible trigger observation | — |
| B7 | 360–420 | 420 | 9 | 10 | 8 | 9 | — | — | — |
| B8 | 420–480 | 480 | 9 | 11 | 8 | 10 | H4 | B7 candidate at 11; B8 eligible trigger observation | — |
| B9 | 480–540 | 540 | 9 | 10 | 8 | 9 | — | — | — |
| B10 | 540–600 | 600 | 9 | 11 | 8 | 10 | — legacy cap; raw attempt 5 in proposed profile | B9 reference at 11; B10 threshold touch under raw continuation | — |

**Reasoning.** After B8 the cap keeps the old correction exhausted, so B10 has no numbered event.

**Review note.** Retain B10 as raw high attempt 5 under the proposed profile. H1–H4 display stays unchanged.

### BC-18 · L1 through L4 reach optional exhaustion

**Context:** `bear_pullback`. **Policies:** baseline.

| Bar | Slot (s) | Ready (s) | O | H | L | C | Expected structure | Candidate / entry evidence | Input event |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- | --- | --- |
| B1 | 0–60 | 60 | 9 | 10 | 7 | 8 | — | — | — |
| B2 | 60–120 | 120 | 9 | 10 | 6 | 7 | L1 | B1 candidate at 6; B2 eligible trigger observation | — |
| B3 | 120–180 | 180 | 8 | 10 | 7 | 9 | — | — | — |
| B4 | 180–240 | 240 | 9 | 10 | 6 | 7 | L2 | B3 candidate at 6; B4 eligible trigger observation | — |
| B5 | 240–300 | 300 | 8 | 10 | 7 | 9 | — | — | — |
| B6 | 300–360 | 360 | 9 | 10 | 6 | 7 | L3 | B5 candidate at 6; B6 eligible trigger observation | — |
| B7 | 360–420 | 420 | 8 | 10 | 7 | 9 | — | — | — |
| B8 | 420–480 | 480 | 9 | 10 | 6 | 7 | L4 | B7 candidate at 6; B8 eligible trigger observation | — |
| B9 | 480–540 | 540 | 8 | 10 | 7 | 9 | — | — | — |
| B10 | 540–600 | 600 | 9 | 10 | 6 | 7 | — legacy cap; raw attempt 5 in proposed profile | B9 reference at 6; B10 threshold touch under raw continuation | — |

**Reasoning.** After B8 the cap keeps the old correction exhausted.

**Review note.** The original cap suppressed B10. The symmetric raw-retention proposal retains it as raw low attempt 5.

### BC-19 · Continue beyond four as an extension

**Context:** `bull_pullback`. **Policies:** `after_four=uncapped`.

| Bar | Slot (s) | Ready (s) | O | H | L | C | Expected structure | Candidate / entry evidence | Input event |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- | --- | --- |
| B1 | 0–60 | 60 | 9 | 10 | 7 | 8 | — | — | — |
| B2 | 60–120 | 120 | 9 | 11 | 8 | 10 | H1 | B1 candidate at 11; B2 eligible trigger observation | — |
| B3 | 120–180 | 180 | 9 | 10 | 8 | 9 | — | — | — |
| B4 | 180–240 | 240 | 9 | 11 | 8 | 10 | H2 | B3 candidate at 11; B4 eligible trigger observation | — |
| B5 | 240–300 | 300 | 9 | 10 | 8 | 9 | — | — | — |
| B6 | 300–360 | 360 | 9 | 11 | 8 | 10 | H3 | B5 candidate at 11; B6 eligible trigger observation | — |
| B7 | 360–420 | 420 | 9 | 10 | 8 | 9 | — | — | — |
| B8 | 420–480 | 480 | 9 | 11 | 8 | 10 | H4 | B7 candidate at 11; B8 eligible trigger observation | — |
| B9 | 480–540 | 540 | 9 | 10 | 8 | 9 | — | — | — |
| B10 | 540–600 | 600 | 9 | 11 | 8 | 10 | extension(5) | B9 candidate at 11; B10 eligible trigger observation | — |

**Reasoning.** Changing the cap preserves labels through H4. The fifth event has no Brooks-style name.

### BC-20 · Outside with both extremes suspends counting

**Context:** `bull_pullback`. **Policies:** baseline.

| Bar | Slot (s) | Ready (s) | O | H | L | C | Expected structure | Candidate / entry evidence | Input event |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- | --- | --- |
| B1 | 0–60 | 60 | 9 | 10 | 7 | 8 | — | — | — |
| B2 | 60–120 | 120 | 9 | 12 | 6 | 11 | ambiguous; suspend | B1 candidate at 11; B2 reaches the threshold; no numbered attempt | — |
| B3 | 120–180 | 180 | 9 | 11 | 7 | 10 | — | — | — |
| B4 | 180–240 | 240 | 10 | 12 | 8 | 11 | — | — | — |

**Reasoning.** B2 breaks both extremes and closes bullish. The body cannot order the extremes.

**Review note.** Baseline E5 would record threshold evidence because candidate invalidation is disabled. Phase 2B preserves threshold evidence independently of the structural suspension.

### BC-21 · Short-side outside remains ambiguous

**Context:** `bear_pullback`. **Policies:** baseline.

| Bar | Slot (s) | Ready (s) | O | H | L | C | Expected structure | Candidate / entry evidence | Input event |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- | --- | --- |
| B1 | 0–60 | 60 | 9 | 10 | 7 | 8 | — | — | — |
| B2 | 60–120 | 120 | 9 | 12 | 6 | 7 | ambiguous; suspend | B1 candidate at 6; B2 reaches the threshold; no numbered attempt | — |

**Reasoning.** A bearish close cannot establish which extreme occurred first.

**Review note.** Baseline E5 would record threshold evidence because candidate invalidation is disabled. Phase 2B preserves threshold evidence independently of the structural suspension.

### BC-22 · One-sided outside high with equal low

**Context:** `bull_pullback`. **Policies:** baseline.

| Bar | Slot (s) | Ready (s) | O | H | L | C | Expected structure | Candidate / entry evidence | Input event |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- | --- | --- |
| B1 | 0–60 | 60 | 9 | 10 | 7 | 8 | — | — | — |
| B2 | 60–120 | 120 | 9 | 11 | 7 | 8 | H1 | B1 candidate at 11; B2 eligible trigger observation | — |

**Reasoning.** Only the high breaks strictly. The equal low is not a second break.

### BC-23 · One-sided outside low with equal high

**Context:** `bear_pullback`. **Policies:** baseline.

| Bar | Slot (s) | Ready (s) | O | H | L | C | Expected structure | Candidate / entry evidence | Input event |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- | --- | --- |
| B1 | 0–60 | 60 | 9 | 10 | 7 | 8 | — | — | — |
| B2 | 60–120 | 120 | 9 | 10 | 6 | 8 | L1 | B1 candidate at 6; B2 eligible trigger observation | — |

**Reasoning.** Only the low breaks strictly. The equal high is not a second break.

### BC-24 · Fresh context after outside ambiguity

**Context:** `bull_pullback`. **Policies:** baseline.

| Bar | Slot (s) | Ready (s) | O | H | L | C | Expected structure | Candidate / entry evidence | Input event |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- | --- | --- |
| B1 | 0–60 | 60 | 9 | 10 | 7 | 8 | — | — | — |
| B2 | 60–120 | 120 | 9 | 12 | 6 | 11 | ambiguous; suspend | B1 candidate at 11; B2 reaches the threshold; no numbered attempt | — |
| B3 | 120–180 | 180 | 9 | 10 | 7 | 8 | — | — | `context=bull_pullback`, `new_correction=True` |
| B4 | 180–240 | 240 | 9 | 11 | 8 | 10 | H1 | B3 candidate at 11; B4 eligible trigger observation | — |

**Reasoning.** The explicitly qualified B3 correction seeds a new comparison.

**Review note.** The conservative structural policy was accepted preliminarily. Phase 2B preserves independent threshold evidence on B2 without numbering it. B3 is the new reference for the H1 at B4.

### BC-25 · Intraday session carry

**Context:** `bull_pullback`. **Policies:** baseline.

| Bar | Slot (s) | Ready (s) | O | H | L | C | Expected structure | Candidate / entry evidence | Input event |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- | --- | --- |
| B1 | 0–60 | 60 | 9 | 10 | 7 | 8 | — | — | — |
| B2 | 60–120 | 120 | 9 | 11 | 8 | 10 | H1 | B1 candidate at 11; B2 eligible trigger observation | — |
| B3 | 86400–86460 | 86460 | 9 | 10 | 8 | 9 | — | — | `new_session=True` |
| B4 | 86460–86520 | 86520 | 9 | 11 | 8 | 10 | H2 | B3 candidate at 11; B4 eligible trigger observation | — |

**Reasoning.** The overnight closure has no expected candle and the carry policy retains the count.

### BC-26 · Intraday session reset

**Context:** `bull_pullback`. **Policies:** `session=reset`.

| Bar | Slot (s) | Ready (s) | O | H | L | C | Expected structure | Candidate / entry evidence | Input event |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- | --- | --- |
| B1 | 0–60 | 60 | 9 | 10 | 7 | 8 | — | — | — |
| B2 | 60–120 | 120 | 9 | 11 | 8 | 10 | H1 | B1 candidate at 11; B2 eligible trigger observation | — |
| B3 | 86400–86460 | 86460 | 9 | 10 | 8 | 9 | reset: session | — | `new_session=True`, `context=bull_pullback`, `new_correction=True` |
| B4 | 86460–86520 | 86520 | 9 | 11 | 8 | 10 | H1 | B3 candidate at 11; B4 eligible trigger observation | — |

**Reasoning.** The same OHLC yields a new H1 when a fresh context qualifies the opening B3.

### BC-27 · Scheduled break carries within a session

**Context:** `bull_pullback`. **Policies:** `session=reset`.

| Bar | Slot (s) | Ready (s) | O | H | L | C | Expected structure | Candidate / entry evidence | Input event |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- | --- | --- |
| B1 | 0–60 | 60 | 9 | 10 | 7 | 8 | — | — | — |
| B2 | 60–120 | 120 | 9 | 11 | 8 | 10 | H1 | B1 candidate at 11; B2 eligible trigger observation | — |
| B3 | 3600–3660 | 3660 | 9 | 10 | 8 | 9 | — | — | `scheduled_break=True` |
| B4 | 3660–3720 | 3720 | 9 | 11 | 8 | 10 | H2 | B3 candidate at 11; B4 eligible trigger observation | — |

**Reasoning.** The midday break does not change the session or introduce a missing slot.

### BC-28 · New leg declared before a directional break

**Context:** `bull_pullback`. **Policies:** baseline.

| Bar | Slot (s) | Ready (s) | O | H | L | C | Expected structure | Candidate / entry evidence | Input event |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- | --- | --- |
| B1 | 0–60 | 60 | 9 | 10 | 7 | 8 | — | — | — |
| B2 | 60–120 | 120 | 9 | 11 | 8 | 10 | H1 | B1 candidate at 11; B2 eligible trigger observation | — |
| B3 | 120–180 | 180 | 10 | 12 | 9 | 11 | reset: new leg | — | `end_correction=new leg` |
| B4 | 180–240 | 240 | 9 | 11 | 8 | 10 | — | — | — |

**Reasoning.** Known new-leg evidence terminates the old correction before B3. No fresh qualification.

### BC-29 · Anchor equality and wick-only crossing

**Context:** `bull_pullback`. **Policies:** `anchor=close_through`, `anchor_price=12`.

| Bar | Slot (s) | Ready (s) | O | H | L | C | Expected structure | Candidate / entry evidence | Input event |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- | --- | --- |
| B1 | 0–60 | 60 | 9 | 10 | 7 | 8 | — | — | — |
| B2 | 60–120 | 120 | 9 | 12 | 8 | 10 | H1 | B1 candidate at 11; B2 eligible trigger observation | — |
| B3 | 120–180 | 180 | 9 | 13 | 8 | 12 | — | — | — |
| B4 | 180–240 | 240 | 10 | 14 | 9 | 13 | reset: anchor | — | — |

**Reasoning.** With anchor 12, B3 trades above it and closes exactly at it. B4 closes above and resets.

### BC-30 · Close-through anchor preserves the same-bar attempt

**Context:** `bear_pullback`. **Policies:** `anchor=close_through`, `anchor_price=5`.

| Bar | Slot (s) | Ready (s) | O | H | L | C | Expected structure | Candidate / entry evidence | Input event |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- | --- | --- |
| B1 | 0–60 | 60 | 9 | 10 | 7 | 8 | — | — | — |
| B2 | 60–120 | 120 | 8 | 9 | 5 | 5 | L1 | B1 candidate at 6; B2 eligible trigger observation | — |
| B3 | 120–180 | 180 | 8 | 9 | 6 | 8 | — | — | — |
| B4 | 180–240 | 240 | 8 | 9 | 4 | 4 | L2; market-structure reset: anchor | B3 candidate at 5; B4 eligible trigger observation | — |

**Reasoning.** B2 equals anchor 5 and gives L1. B3 rearms with a higher low. B4 breaks B3's low and closes below 5. B4 remains L2 and retains the eligible trigger. Record the market-structure reset as a separate event at the same knowledge time, 240s.

### BC-31 · Declared missing minute resets adjacency

**Context:** `bull_pullback`. **Policies:** baseline.

| Bar | Slot (s) | Ready (s) | O | H | L | C | Expected structure | Candidate / entry evidence | Input event |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- | --- | --- |
| B1 | 0–60 | 60 | 9 | 10 | 7 | 8 | — | — | — |
| B2 | 60–120 | 120 | 9 | 11 | 8 | 10 | H1 | B1 candidate at 11; B2 eligible trigger observation | — |
| B3 | 120–180 | — | — | — | — | — | reset: data gap (data quality) | — | `declare_missing_at_s=180` |
| B4 | 180–240 | 240 | 9 | 10 | 8 | 9 | — | — | `context=bull_pullback`, `new_correction=True` |
| B5 | 240–300 | 300 | 9 | 11 | 8 | 10 | H1 | B4 candidate at 11; B5 eligible trigger observation | — |

**Reasoning.** B3 is a scheduled slot declared missing before B4. Fresh B4 qualification seeds a new run.

**Review note.** B3 is a data-quality reset. It does not imply a completed leg, a new trend, or a market-structure turn.

### BC-32 · Out-of-order publication waits for the prefix

**Context:** `bull_pullback`. **Policies:** baseline.

| Bar | Slot (s) | Ready (s) | O | H | L | C | Expected structure | Candidate / entry evidence | Input event |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- | --- | --- |
| B1 | 0–60 | 60 | 9 | 10 | 7 | 8 | — | — | — |
| B2 | 60–120 | 200 | 9 | 11 | 8 | 10 | H1 @200s | B1 candidate at 11; B2 threshold touch; evidence arrives at 200s | — |
| B3 | 120–180 | 180 | 9 | 10 | 8 | 9 | gap pending at 180s | — | — |
| B4 | 180–240 | 240 | 9 | 11 | 8 | 10 | H2 @240s | B3 candidate at 11; B4 threshold touch; too late for this slot | — |

**Reasoning.** B2 closes at 120s and arrives at 200s, after B3. Process B2 then B3 at 200s.

**Review note.** At B4 open (180s), B2 has not arrived, so the prior state needed for the B3 candidate is not ready. H2 can still be annotated when B4 is known at 240s.

### BC-33 · Opening gap beyond a live trigger

**Context:** `bull_pullback`. **Policies:** baseline.

| Bar | Slot (s) | Ready (s) | O | H | L | C | Expected structure | Candidate / entry evidence | Input event |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- | --- | --- |
| B1 | 0–60 | 60 | 9 | 10 | 7 | 8 | — | — | — |
| B2 | 60–120 | 120 | 13 | 14 | 12 | 13 | H1 | B1 candidate at 11; B2 eligible trigger observation | — |

**Reasoning.** B2 opens above the trigger at 11. Opening evidence establishes a trigger, without a fill price.

**Explicit entry expectation.** B1 candidate → B2 opening trigger at open 13; no claim of a fill at 11.

### BC-34 · Open establishes trigger before later adverse move

**Context:** `bull_pullback`. **Policies:** `invalidation=opposite_extreme`.

| Bar | Slot (s) | Ready (s) | O | H | L | C | Expected structure | Candidate / entry evidence | Input event |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- | --- | --- |
| B1 | 0–60 | 60 | 9 | 10 | 7 | 8 | — | — | — |
| B2 | 60–120 | 120 | 11 | 13 | 6 | 8 | ambiguous; suspend | B1 candidate at 11; B2 reaches the threshold at open | — |

**Reasoning.** The structurally outside candle opens at the trigger before any later breach below it.

**Explicit entry expectation.** B1 candidate → B2 opening trigger; later touch of 7 is not a pre-trigger invalidation.

### BC-35 · Both levels touched after an interior open

**Context:** `bull_pullback`. **Policies:** `invalidation=opposite_extreme`.

| Bar | Slot (s) | Ready (s) | O | H | L | C | Expected structure | Candidate / entry evidence | Input event |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- | --- | --- |
| B1 | 0–60 | 60 | 9 | 10 | 7 | 8 | — | — | — |
| B2 | 60–120 | 120 | 9 | 11 | 7 | 9 | H1 | B1 candidate at 11; B2 threshold touch; executable trigger indeterminate | — |

**Reasoning.** The equal B2 low is not a structural downside break, but it touches the candidate invalidation.

**Explicit entry expectation.** B1 candidate → B2 ambiguous_trigger; suppress executable trigger.

### BC-36 · Ineligible opening despite a later-known H1

**Context:** `bull_pullback`. **Policies:** baseline.

| Bar | Slot (s) | Ready (s) | O | H | L | C | Expected structure | Candidate / entry evidence | Input event |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- | --- | --- |
| B1 | 0–60 | 90 | 9 | 10 | 7 | 8 | — | — | — |
| B2 | 60–120 | 120 | 9 | 11 | 8 | 10 | H1 | B1 candidate at 11; B2 threshold touch; too late for this slot | — |

**Reasoning.** B1 arrives 30 seconds into B2. B2's high gives no crossing time within the interval.

**Explicit entry expectation.** B1 candidate → late for B2; no executable trigger.

### BC-37 · Equal timestamp with unknown processing order

**Context:** `bull_pullback`. **Policies:** `equal_open=unknown`.

| Bar | Slot (s) | Ready (s) | O | H | L | C | Expected structure | Candidate / entry evidence | Input event |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- | --- | --- |
| B1 | 0–60 | 60 | 9 | 10 | 7 | 8 | — | — | — |
| B2 | 60–120 | 120 | 9 | 11 | 8 | 10 | H1 | B1 candidate at 11; B2 threshold touch; open-time order unknown | — |

**Reasoning.** B1 availability equals B2's scheduled open; source ordering is unspecified.

**Explicit entry expectation.** B1 candidate → ordering_unknown at B2 open.

### BC-38 · One-slot expiry even if price breaks a bar later

**Context:** `bull_pullback`. **Policies:** baseline.

| Bar | Slot (s) | Ready (s) | O | H | L | C | Expected structure | Candidate / entry evidence | Input event |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- | --- | --- |
| B1 | 0–60 | 60 | 9 | 10 | 7 | 8 | — | — | — |
| B2 | 60–120 | 120 | 9 | 10 | 8 | 9 | — | — | — |
| B3 | 120–180 | 180 | 9 | 11 | 8 | 10 | H1 | B2 candidate at 11; B3 eligible trigger observation | — |

**Reasoning.** The B1 threshold is 11 but B2 only reaches 10. B3 is an attempt against B2.

**Explicit entry expectation.** B1 candidate → expired at B2 close; B2 candidate → B3 trigger under ordered equality.

### BC-39 · Bounded later-slot variant with proven no prior crossing

**Context:** `bull_pullback`. **Policies:** `signal_window=first_eligible_within_two`.

| Bar | Slot (s) | Ready (s) | O | H | L | C | Expected structure | Candidate / entry evidence | Input event |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- | --- | --- |
| B1 | 0–60 | 90 | 9 | 10 | 7 | 8 | — | — | — |
| B2 | 60–120 | 120 | 9 | 10 | 8 | 9 | — | — | — |
| B3 | 120–180 | 180 | 9 | 11 | 8 | 10 | H1 | B2 candidate at 11; B3 threshold touch; B1's earlier candidate also reviewed | — |

**Reasoning.** B1 arrives during B2. At B3 open B2 is available and establishes no prior touch of 11.

**Explicit entry expectation.** B1 candidate → B3 trigger for the older B1 candidate; B3 structure compares to B2.

**Review note.** The one-slot baseline marks B1 late. The two-slot variant can recognize B1 at B3; B2 independently supplies the structural reference. Order priority if both candidates are live is unresolved.

### BC-40 · Bounded later-slot variant with prior crossing

**Context:** `bull_pullback`. **Policies:** `signal_window=first_eligible_within_two`.

| Bar | Slot (s) | Ready (s) | O | H | L | C | Expected structure | Candidate / entry evidence | Input event |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- | --- | --- |
| B1 | 0–60 | 90 | 9 | 10 | 7 | 8 | — | — | — |
| B2 | 60–120 | 120 | 9 | 11 | 8 | 10 | H1 | B1 candidate at 11; B2 threshold touch; too late for this slot | — |
| B3 | 120–180 | 180 | 10 | 12 | 9 | 11 | — | — | — |

**Reasoning.** By B3 open B2 is available and shows the B1 threshold was already crossed.

**Explicit entry expectation.** B1 candidate → withdrawn before B3; prior crossing in B2.

### BC-41 · Eligible long candidate invalidated without trigger

**Context:** `bull_pullback`. **Policies:** `invalidation=opposite_extreme`.

| Bar | Slot (s) | Ready (s) | O | H | L | C | Expected structure | Candidate / entry evidence | Input event |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- | --- | --- |
| B1 | 0–60 | 60 | 9 | 10 | 7 | 8 | — | — | — |
| B2 | 60–120 | 120 | 8 | 10 | 6 | 9 | — | — | — |

**Reasoning.** B2 reaches the adverse level but does not reach 11.

**Explicit entry expectation.** B1 candidate → invalidated in B2.

### BC-42 · Qualification received after the opening

**Context:** `bull_pullback`. **Policies:** baseline.

| Bar | Slot (s) | Ready (s) | O | H | L | C | Expected structure | Candidate / entry evidence | Input event |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- | --- | --- |
| B1 | 0–60 | 60 | 9 | 10 | 7 | 8 | — | — | `context=neutral`, `new_correction=True` |
| B2 | 60–120 | 120 | 9 | 11 | 8 | 10 | — | — | `context=bull_pullback`, `new_correction=True`, `available_s=90` |
| B3 | 120–180 | 180 | 10 | 12 | 9 | 11 | — | — | — |
| B4 | 180–240 | 240 | 11 | 13 | 10 | 12 | H1 | B3 candidate at 13; B4 eligible trigger observation | — |

**Reasoning.** Context arrives during B2. B3 is the first eligible seed at its opening; B4 breaks B3's high.

## Additional paired review examples BC-43–BC-58

Each bullish example is followed by a bearish mirror. Mirrored prices use `P′ = 240 − P` with high and low exchanged. Full numerical values are supplied below. These examples are new proposals for independent review.

### BC-43 · Consecutive higher highs after H1

**Context:** `bull_pullback`. **Policies:** baseline.

| Bar | Slot (s) | Ready (s) | O | H | L | C | Expected structure | Candidate / entry evidence | Input event |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- | --- | --- |
| B1 | 0–60 | 60 | 103 | 105 | 101 | 102 | — | — | — |
| B2 | 60–120 | 120 | 103 | 107 | 102 | 106 | H1 | B1 candidate at 106; B2 eligible trigger observation | — |
| B3 | 120–180 | 180 | 106 | 109 | 104 | 108 | — | — | — |
| B4 | 180–240 | 240 | 108 | 111 | 106 | 110 | — | — | — |
| B5 | 240–300 | 300 | 110 | 112 | 108 | 111 | — | — | — |

**Reasoning.** B2 exceeds B1. B3–B5 keep extending in the same direction; there is no rearming bar.

### BC-44 · Consecutive lower lows after L1

**Context:** `bear_pullback`. **Policies:** baseline.

| Bar | Slot (s) | Ready (s) | O | H | L | C | Expected structure | Candidate / entry evidence | Input event |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- | --- | --- |
| B1 | 0–60 | 60 | 137 | 139 | 135 | 138 | — | — | — |
| B2 | 60–120 | 120 | 137 | 138 | 133 | 134 | L1 | B1 candidate at 134; B2 eligible trigger observation | — |
| B3 | 120–180 | 180 | 134 | 136 | 131 | 132 | — | — | — |
| B4 | 180–240 | 240 | 132 | 134 | 129 | 130 | — | — | — |
| B5 | 240–300 | 300 | 130 | 132 | 128 | 129 | — | — | — |

**Reasoning.** B2 undercuts B1. B3–B5 keep extending in the same direction; there is no rearming bar.

### BC-45 · H2 attempt closes bearish

**Context:** `bull_pullback`. **Policies:** baseline.

| Bar | Slot (s) | Ready (s) | O | H | L | C | Expected structure | Candidate / entry evidence | Input event |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- | --- | --- |
| B1 | 0–60 | 60 | 103 | 105 | 100 | 102 | — | — | — |
| B2 | 60–120 | 120 | 103 | 108 | 101 | 107 | H1 | B1 candidate at 106; B2 eligible trigger observation | — |
| B3 | 120–180 | 180 | 105 | 106 | 102 | 104 | — | — | — |
| B4 | 180–240 | 240 | 105 | 107 | 102 | 103 | H2 | B3 candidate at 107; B4 eligible trigger observation | — |

**Reasoning.** B3 rearms. B4 reaches 107 above B3's 106 high even though B4 closes below its open.

### BC-46 · L2 attempt closes bullish

**Context:** `bear_pullback`. **Policies:** baseline.

| Bar | Slot (s) | Ready (s) | O | H | L | C | Expected structure | Candidate / entry evidence | Input event |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- | --- | --- |
| B1 | 0–60 | 60 | 137 | 140 | 135 | 138 | — | — | — |
| B2 | 60–120 | 120 | 137 | 139 | 132 | 133 | L1 | B1 candidate at 134; B2 eligible trigger observation | — |
| B3 | 120–180 | 180 | 135 | 138 | 134 | 136 | — | — | — |
| B4 | 180–240 | 240 | 135 | 138 | 133 | 137 | L2 | B3 candidate at 133; B4 eligible trigger observation | — |

**Reasoning.** B3 rearms. B4 undercuts B3's low even though B4 closes above its open.

### BC-47 · H2 occurs below H1

**Context:** `bull_pullback`. **Policies:** baseline.

| Bar | Slot (s) | Ready (s) | O | H | L | C | Expected structure | Candidate / entry evidence | Input event |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- | --- | --- |
| B1 | 0–60 | 60 | 105 | 108 | 101 | 104 | — | — | — |
| B2 | 60–120 | 120 | 104 | 111 | 102 | 109 | H1 | B1 candidate at 109; B2 eligible trigger observation | — |
| B3 | 120–180 | 180 | 104 | 106 | 100 | 101 | — | — | — |
| B4 | 180–240 | 240 | 102 | 107 | 101 | 106 | H2 | B3 candidate at 107; B4 eligible trigger observation | — |

**Reasoning.** H2's threshold is 107 versus 109 for H1, and its observed high is 107 versus 111. The count compares adjacent bars within the correction.

### BC-48 · L2 occurs above L1

**Context:** `bear_pullback`. **Policies:** baseline.

| Bar | Slot (s) | Ready (s) | O | H | L | C | Expected structure | Candidate / entry evidence | Input event |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- | --- | --- |
| B1 | 0–60 | 60 | 135 | 139 | 132 | 136 | — | — | — |
| B2 | 60–120 | 120 | 136 | 138 | 129 | 131 | L1 | B1 candidate at 131; B2 eligible trigger observation | — |
| B3 | 120–180 | 180 | 136 | 140 | 134 | 139 | — | — | — |
| B4 | 180–240 | 240 | 138 | 139 | 133 | 134 | L2 | B3 candidate at 133; B4 eligible trigger observation | — |

**Reasoning.** L2's threshold is 133 versus 131 for L1, and its low is 133 versus 129. The count compares adjacent bars within the correction.

### BC-49 · H2 occurs above H1

**Context:** `bull_pullback`. **Policies:** baseline.

| Bar | Slot (s) | Ready (s) | O | H | L | C | Expected structure | Candidate / entry evidence | Input event |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- | --- | --- |
| B1 | 0–60 | 60 | 103 | 105 | 99 | 102 | — | — | — |
| B2 | 60–120 | 120 | 103 | 107 | 100 | 106 | H1 | B1 candidate at 106; B2 eligible trigger observation | — |
| B3 | 120–180 | 180 | 104 | 106 | 101 | 103 | — | — | — |
| B4 | 180–240 | 240 | 104 | 110 | 102 | 109 | H2 | B3 candidate at 107; B4 eligible trigger observation | — |

**Reasoning.** B3 rearms. H2's threshold is 107 versus 106 for H1, and its observed high is 110 versus 107. The supplied context has not declared a new leg.

### BC-50 · L2 occurs below L1

**Context:** `bear_pullback`. **Policies:** baseline.

| Bar | Slot (s) | Ready (s) | O | H | L | C | Expected structure | Candidate / entry evidence | Input event |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- | --- | --- |
| B1 | 0–60 | 60 | 137 | 141 | 135 | 138 | — | — | — |
| B2 | 60–120 | 120 | 137 | 140 | 133 | 134 | L1 | B1 candidate at 134; B2 eligible trigger observation | — |
| B3 | 120–180 | 180 | 136 | 139 | 134 | 137 | — | — | — |
| B4 | 180–240 | 240 | 136 | 138 | 130 | 131 | L2 | B3 candidate at 133; B4 eligible trigger observation | — |

**Reasoning.** B3 rearms. L2's threshold is 133 versus 134 for L1, and its observed low is 130 versus 133. The supplied context has not declared a new leg.

### BC-51 · Completed upward leg followed by a new correction

**Context:** `bull_pullback`. **Policies:** baseline.

| Bar | Slot (s) | Ready (s) | O | H | L | C | Expected structure | Candidate / entry evidence | Input event |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- | --- | --- |
| B1 | 0–60 | 60 | 103 | 105 | 100 | 102 | — | — | — |
| B2 | 60–120 | 120 | 103 | 108 | 101 | 107 | H1 | B1 candidate at 106; B2 eligible trigger observation | — |
| B3 | 120–180 | 180 | 107 | 111 | 105 | 110 | — | — | — |
| B4 | 180–240 | 240 | 110 | 115 | 109 | 114 | — | — | — |
| B5 | 240–300 | 300 | 113 | 114 | 110 | 111 | reset: new leg | — | `end_correction=new leg` |
| B6 | 300–360 | 360 | 110 | 112 | 107 | 108 | — | — | `context=bull_pullback`, `new_correction=True` |
| B7 | 360–420 | 420 | 109 | 114 | 108 | 113 | H1 | B6 candidate at 113; B7 eligible trigger observation | — |

**Reasoning.** A new-leg declaration at B5 open ends the original correction after B4. B6 seeds the next qualified correction. B7 is H1 again.

### BC-52 · Completed downward leg followed by a new correction

**Context:** `bear_pullback`. **Policies:** baseline.

| Bar | Slot (s) | Ready (s) | O | H | L | C | Expected structure | Candidate / entry evidence | Input event |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- | --- | --- |
| B1 | 0–60 | 60 | 137 | 140 | 135 | 138 | — | — | — |
| B2 | 60–120 | 120 | 137 | 139 | 132 | 133 | L1 | B1 candidate at 134; B2 eligible trigger observation | — |
| B3 | 120–180 | 180 | 133 | 135 | 129 | 130 | — | — | — |
| B4 | 180–240 | 240 | 130 | 131 | 125 | 126 | — | — | — |
| B5 | 240–300 | 300 | 127 | 130 | 126 | 129 | reset: new leg | — | `end_correction=new leg` |
| B6 | 300–360 | 360 | 130 | 133 | 128 | 132 | — | — | `context=bear_pullback`, `new_correction=True` |
| B7 | 360–420 | 420 | 131 | 132 | 126 | 127 | L1 | B6 candidate at 127; B7 eligible trigger observation | — |

**Reasoning.** A new-leg declaration at B5 open ends the original correction after B4. B6 seeds the next qualified correction. B7 is L1 again.

### BC-53 · Prolonged correction with fifth and sixth raw high attempts

**Context:** `bull_pullback`. **Policies:** `after_four=raw_retention`.

| Bar | Slot (s) | Ready (s) | O | H | L | C | Expected structure | Candidate / entry evidence | Input event |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- | --- | --- |
| B1 | 0–60 | 60 | 115 | 120 | 111 | 114 | — | — | — |
| B2 | 60–120 | 120 | 115 | 123 | 112 | 121 | H1 | B1 candidate at 121; B2 eligible trigger observation | — |
| B3 | 120–180 | 180 | 119 | 120 | 109 | 112 | — | — | — |
| B4 | 180–240 | 240 | 113 | 122 | 110 | 119 | H2 | B3 candidate at 121; B4 eligible trigger observation | — |
| B5 | 240–300 | 300 | 116 | 119 | 107 | 110 | — | — | — |
| B6 | 300–360 | 360 | 111 | 121 | 108 | 118 | H3 | B5 candidate at 120; B6 eligible trigger observation | — |
| B7 | 360–420 | 420 | 115 | 118 | 105 | 108 | — | — | — |
| B8 | 420–480 | 480 | 109 | 120 | 106 | 117 | H4 | B7 candidate at 119; B8 eligible trigger observation | — |
| B9 | 480–540 | 540 | 114 | 117 | 103 | 106 | — | — | — |
| B10 | 540–600 | 600 | 107 | 119 | 104 | 115 | extension(5) | B9 candidate at 118; B10 eligible trigger observation | — |
| B11 | 600–660 | 660 | 112 | 116 | 101 | 104 | — | — | — |
| B12 | 660–720 | 720 | 105 | 118 | 102 | 114 | extension(6) | B11 candidate at 117; B12 eligible trigger observation | — |

**Reasoning.** Lower highs on B3, B5, B7, B9 and B11 rearm the count. B10 and B12 are raw high attempts 5 and 6 (H5/H6 shorthand), with no standard H5/H6 display label.

### BC-54 · Prolonged correction with fifth and sixth raw low attempts

**Context:** `bear_pullback`. **Policies:** `after_four=raw_retention`.

| Bar | Slot (s) | Ready (s) | O | H | L | C | Expected structure | Candidate / entry evidence | Input event |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- | --- | --- |
| B1 | 0–60 | 60 | 125 | 129 | 120 | 126 | — | — | — |
| B2 | 60–120 | 120 | 125 | 128 | 117 | 119 | L1 | B1 candidate at 119; B2 eligible trigger observation | — |
| B3 | 120–180 | 180 | 121 | 131 | 120 | 128 | — | — | — |
| B4 | 180–240 | 240 | 127 | 130 | 118 | 121 | L2 | B3 candidate at 119; B4 eligible trigger observation | — |
| B5 | 240–300 | 300 | 124 | 133 | 121 | 130 | — | — | — |
| B6 | 300–360 | 360 | 129 | 132 | 119 | 122 | L3 | B5 candidate at 120; B6 eligible trigger observation | — |
| B7 | 360–420 | 420 | 125 | 135 | 122 | 132 | — | — | — |
| B8 | 420–480 | 480 | 131 | 134 | 120 | 123 | L4 | B7 candidate at 121; B8 eligible trigger observation | — |
| B9 | 480–540 | 540 | 126 | 137 | 123 | 134 | — | — | — |
| B10 | 540–600 | 600 | 133 | 136 | 121 | 125 | extension(5) | B9 candidate at 122; B10 eligible trigger observation | — |
| B11 | 600–660 | 660 | 128 | 139 | 124 | 136 | — | — | — |
| B12 | 660–720 | 720 | 135 | 138 | 122 | 126 | extension(6) | B11 candidate at 123; B12 eligible trigger observation | — |

**Reasoning.** Higher lows on B3, B5, B7, B9 and B11 rearm the count. B10 and B12 are raw low attempts 5 and 6 (L5/L6 shorthand), with no standard L5/L6 display label.

### BC-55 · Wedge-shaped bullish pullback

**Context:** `bull_pullback`. **Policies:** baseline.

| Bar | Slot (s) | Ready (s) | O | H | L | C | Expected structure | Candidate / entry evidence | Input event |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- | --- | --- |
| B1 | 0–60 | 60 | 107 | 110 | 103 | 104 | — | — | — |
| B2 | 60–120 | 120 | 105 | 112 | 105 | 111 | H1 | B1 candidate at 111; B2 eligible trigger observation | — |
| B3 | 120–180 | 180 | 106 | 108 | 101 | 103 | — | — | — |
| B4 | 180–240 | 240 | 104 | 110 | 103 | 109 | H2 | B3 candidate at 109; B4 eligible trigger observation | — |
| B5 | 240–300 | 300 | 104 | 106 | 100 | 102 | — | — | — |
| B6 | 300–360 | 360 | 102 | 108 | 101 | 107 | H3 | B5 candidate at 107; B6 eligible trigger observation | — |

**Reasoning.** B1, B3, B5 make three lows at 103, 101, 100 with shrinking increments. B2, B4, B6 are H1–H3 within the supplied correction. Shape is review context.

### BC-56 · Wedge-shaped bearish pullback

**Context:** `bear_pullback`. **Policies:** baseline.

| Bar | Slot (s) | Ready (s) | O | H | L | C | Expected structure | Candidate / entry evidence | Input event |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- | --- | --- |
| B1 | 0–60 | 60 | 133 | 137 | 130 | 136 | — | — | — |
| B2 | 60–120 | 120 | 135 | 135 | 128 | 129 | L1 | B1 candidate at 129; B2 eligible trigger observation | — |
| B3 | 120–180 | 180 | 134 | 139 | 132 | 137 | — | — | — |
| B4 | 180–240 | 240 | 136 | 137 | 130 | 131 | L2 | B3 candidate at 131; B4 eligible trigger observation | — |
| B5 | 240–300 | 300 | 136 | 140 | 134 | 138 | — | — | — |
| B6 | 300–360 | 360 | 138 | 139 | 132 | 133 | L3 | B5 candidate at 133; B6 eligible trigger observation | — |

**Reasoning.** B1, B3, B5 make three highs at 137, 139, 140 with shrinking increments. B2, B4, B6 are L1–L3 within the supplied correction. Shape is review context.

### BC-57 · Double-bottom pullback

**Context:** `bull_pullback`. **Policies:** baseline.

| Bar | Slot (s) | Ready (s) | O | H | L | C | Expected structure | Candidate / entry evidence | Input event |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- | --- | --- |
| B1 | 0–60 | 60 | 104 | 108 | 100 | 102 | — | — | — |
| B2 | 60–120 | 120 | 103 | 110 | 102 | 109 | H1 | B1 candidate at 109; B2 eligible trigger observation | — |
| B3 | 120–180 | 180 | 105 | 107 | 100 | 102 | — | — | — |
| B4 | 180–240 | 240 | 103 | 109 | 101 | 108 | H2 | B3 candidate at 108; B4 eligible trigger observation | — |

**Reasoning.** B1 and B3 share a low of 100. B3 has a lower high, so it rearms the count. B4 is H2. Double-bottom shape is supplied context, without a separate pattern label.

### BC-58 · Double-top pullback

**Context:** `bear_pullback`. **Policies:** baseline.

| Bar | Slot (s) | Ready (s) | O | H | L | C | Expected structure | Candidate / entry evidence | Input event |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- | --- | --- |
| B1 | 0–60 | 60 | 136 | 140 | 132 | 138 | — | — | — |
| B2 | 60–120 | 120 | 137 | 138 | 130 | 131 | L1 | B1 candidate at 131; B2 eligible trigger observation | — |
| B3 | 120–180 | 180 | 135 | 140 | 133 | 138 | — | — | — |
| B4 | 180–240 | 240 | 137 | 139 | 131 | 132 | L2 | B3 candidate at 132; B4 eligible trigger observation | — |

**Reasoning.** B1 and B3 share a high of 140. B3 has a higher low, so it rearms the count. B4 is L2. Double-top shape is supplied context, without a separate pattern label.

## Phase 2B supplementary examples BC-59–BC-61

These three cases were authored for the amendments and were outside the independent review of the original 58 cases. All three explicitly enable the optional anchor policy.

### BC-59 · Mirror of BC-30

Bull pullback. Reference anchor 15 is known in advance. Tick size is one unit.

| Bar | Slot (s) | Ready (s) | O | H | L | C | Structure and evidence |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- |
| B1 | 0–60 | 60 | 11 | 13 | 10 | 12 | Seed |
| B2 | 60–120 | 120 | 12 | 15 | 11 | 15 | H1 and trigger at 14 against B1. Close equals the anchor. |
| B3 | 120–180 | 180 | 12 | 14 | 11 | 12 | Rearm; candidate threshold 15. |
| B4 | 180–240 | 240 | 12 | 16 | 11 | 16 | H2 and trigger against B3. Emit the separate close-through reset at 240s. |

### BC-60 · Signal and anchor bar arrive late

Bear pullback. Reference anchor 5 is known in advance. The structural cutoff before B4 becomes available cannot report either L2 or the anchor reset.

| Bar | Slot (s) | Ready (s) | O | H | L | C | Structure and evidence |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- |
| B1 | 0–60 | 60 | 9 | 10 | 7 | 8 | Seed |
| B2 | 60–120 | 120 | 8 | 9 | 5 | 5 | L1 and trigger at 6 against B1. Close equals the anchor. |
| B3 | 120–180 | 215 | 8 | 9 | 6 | 8 | Rearm; candidate threshold 5 becomes known after B4 opens. |
| B4 | 180–240 | 270 | 8 | 9 | 4 | 4 | At 270s emit L2 and the reset, effective on the 240s close. Record the observed touch as late; no executable trigger. |

### BC-61 · Outside bar, opening trigger, and anchor reset

Bull pullback with anchor 12 and optional invalidation at the opposite signal extreme enabled. B2 opens at the candidate trigger, so the later adverse touch cannot imply pre-trigger invalidation.

| Bar | Slot (s) | Ready (s) | O | H | L | C | Structure and evidence |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- |
| B1 | 0–60 | 60 | 9 | 10 | 7 | 8 | Seed; threshold 11 and invalidation 7. |
| B2 | 60–120 | 120 | 11 | 14 | 6 | 13 | Opening trigger observation, unnumbered dual-strict ambiguity, and separate anchor reset. All are recorded at 120s. |

## Decisions for independent assessment

1. Confirm strict adjacent-extreme mechanics, equality handling, range context, and rearming. Decide whether any examples should use a different reference after a qualifying inside bar or a larger/nested correction.
2. Approve preservation of raw ordinals beyond four, clarify display of raw H5/H6 or L5/L6 shorthand, and decide whether extensions should have their own candidate eligibility.
3. Approve objective new-leg and session profiles before using them in research. Data-quality, market-structure and session resets remain distinct. Phase 2B preserves same-bar attempt and trigger evidence when an optional anchor resolves.
4. Confirm that dual-strict outside bars suspend a structural label and decide whether suspension also vetoes an otherwise eligible entry-side threshold observation. Resolve ties, gaps through trigger thresholds, and the use of finer point-in-time data separately from fill modelling.
5. Select the one-slot or bounded later-slot candidate policy, the rule for equality at an open, the processing buffer, and priority for overlapping candidates. Separate retrospective event availability from actionable timing under every profile.
6. Approve schedule sources and late-data deadlines before research. Require an independently labelled fixture set and check that adding future data cannot rewrite published historical decisions.
7. Treat wedge and double-bottom/top shapes in this pack as supplied descriptions. Decide whether any objective geometry rules should be added in a separate, independently reviewed specification.
