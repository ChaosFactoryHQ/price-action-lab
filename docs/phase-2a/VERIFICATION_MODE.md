# Dashboard annotation verification design

**Design for review.** This mode is for reviewing annotations against versioned historical or synthetic data. It can be added after approval of the event contract and detector rules.

Phase 2C implements the single-workstation review workflow, the append-only local ledger,
and CSV/JSON exports described in the [dashboard instructions](../../README.md#pattern-analysis-and-local-verification).
Blind-review controls, adjudication roles, and chart overlays for manual-only annotations remain
future work.

## Review flow

1. Select a dataset version, calendar, timeframe, detector run, and cutoff. Show whether the view is retrospective or cutoff-limited. The existing chart supports both real UTC bar identities and display-only compressed coordinates. Snap selected bars to their actual identifiers, including any unavailable scheduled slots.
2. Queue annotations alongside their context ID, rule version, availability, reference bar, attempt bar, candidate trigger status, and ambiguity reason. Use different styles for proposals, manual corrections, and ambiguous or missing bars. Show expected and actual inputs around the event. Toggle relevant context and anchor overlays independently.
3. Select **Accept**, **Reject**, or **Correct**. Corrections can change direction, ordinal, reference/attempt/trigger bar, context, or ambiguity status. Reviewers may also add a manual event where the detector omitted one. Require a reason on rejection or correction and validate that selected bar IDs belong to the chosen series. A review cannot create a simulated fill or mark an order executable.
4. Offer a blind pass that hides detector labels until initial manual review is saved. Support replay limited to data and context available at the selected cutoff. Clearly mark an optional full-history view for retrospective work. Preserve disagreements for adjudication by another reviewer rather than averaging labels or silently choosing the latest reviewer.
5. Compare reviewed and proposed events by side, ordinal, time, and event type. Report disagreements, ambiguous cases, and omissions with the run IDs needed to reproduce them. Export a manifest linking manual judgments to the exact inputs. Keep review material disjoint from a held-out evaluation set if it informed rule changes.

## Persistence and integrity

Maintain immutable detector run manifests and generated event records. A manifest identifies the dataset ID, dataset version and checksum, instrument, timeframe, calendar and context versions, specification version, detector code version or revision, policy hash, and replay mode/cutoff. Generated events have stable event IDs within the manifest. Re-running a different detector or policy makes a new run. Historical versions stay comparable.

Store manual reviews in a physically separate local store or table keyed by dataset version and run ID. Use append-only records with the fields below. Corrections preserve the original proposal and create an independent annotation with its own ID. Manual-only reviews can use the same dataset/version keys with no generated event reference.

| Field group | Contents |
| --- | --- |
| Identity | Review ID, reviewer ID or pseudonym, target dataset/version/checksum, detector run/version if applicable, optional proposal ID, and selected UTC bar IDs |
| Decision | Accept, reject, correct, add, or adjudicate. Include reason code, free-text rationale, and corrected structured fields if applicable. |
| Timing | Review recorded time, evidence cutoff, retrospective or cutoff-limited mode, and superseded review ID if applicable |
| Provenance | Calendar, context, specification, detector, and policy versions, plus adjudication links for conflicts |

Use optimistic concurrency on a review chain so simultaneous edits can be retained as disagreements. Never overwrite proposals from the dashboard. At chart playback time, apply the data cutoff before rendering any proposal. Review timestamps, later hindsight, superseding judgments, and notes remain separate from the historical decision inputs. A review is ground truth for the reviewed dataset and policy only after adjudication. It is never an input to the run it reviewed.

## Items to approve before building

Approve the event ID scheme, review export format, conflict resolution roles, and whether detector event availability should be checked independently from human retrospective labels in scoring. Decide whether the first mode needs multi-user persistence or local per-user review files. No credentials or external transfer are required for the proposed local design.
