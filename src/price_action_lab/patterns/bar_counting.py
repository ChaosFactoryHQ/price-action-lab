"""Replay a versioned scheduled candle stream without rewriting emitted events."""

from collections.abc import Iterable
from dataclasses import dataclass, field
from datetime import datetime
from decimal import Context as DecimalContext
from decimal import Decimal, localcontext
from itertools import groupby

from price_action_lab.data.aggregation import Timeframe, session_windows
from price_action_lab.data.models import MINUTE, Bar, utc
from price_action_lab.data.sessions import Calendar

from .counting_models import (
    Ambiguity,
    Attempt,
    AttemptRelation,
    Availability,
    Boundary,
    BoundaryKind,
    Candidate,
    Context,
    Detection,
    Diagnostic,
    EntryStatus,
    Event,
    Gap,
    Observation,
    OpeningGap,
    Policy,
    Provenance,
    SessionHandling,
    Side,
    SignalWindow,
    Slot,
)
from .entry import Pending, assess, evidence

Input = Observation | Gap


def calendar_slots(calendar: Calendar, timeframe: Timeframe) -> tuple[Slot, ...]:
    """Use the same scheduled windows as Phase 1, with UTC close IDs."""
    return tuple(
        Slot(
            window[-1].isoformat(), window[0] - MINUTE, window[-1], session.trading_date.isoformat()
        )
        for session in calendar.sessions
        for window in session_windows(session, Timeframe(timeframe))
    )


def detect(
    slots: Iterable[Slot],
    observations: Iterable[Observation],
    contexts: Iterable[Context],
    *,
    provenance: Provenance,
    as_of: datetime,
    policy: Policy = Policy(),
    gaps: Iterable[Gap] = (),
) -> Detection:
    """Return a deterministic immutable event prefix as known at the specified cutoff."""
    cutoff = utc(as_of)
    ordered_slots = tuple(slots)
    indices = {slot.id: i for i, slot in enumerate(ordered_slots)}
    if len(indices) != len(ordered_slots) or any(
        first.closes > second.opens for first, second in zip(ordered_slots, ordered_slots[1:])
    ):
        raise ValueError("Schedule slots must have unique IDs and be ordered without overlap")
    known_contexts: dict[str, Context] = {}
    for item in contexts:
        if item.available_at <= cutoff:
            prior = known_contexts.setdefault(item.id, item)
            if prior != item:
                raise ValueError(f"Conflicting context records for {item.id}")
    with localcontext(DecimalContext(prec=1024)):
        ordered_contexts = tuple(sorted(known_contexts.values(), key=_context_ready))
        engine = _Replay(ordered_slots, indices, ordered_contexts, policy)
        engine.run(observations, gaps, cutoff)
    return Detection(provenance, policy, tuple(engine.events))


@dataclass
class _Replay:
    slots: tuple[Slot, ...]
    indices: dict[str, int]
    contexts: tuple[Context, ...]
    policy: Policy
    events: list[Event] = field(default_factory=list, init=False)
    accepted: dict[int, Input] = field(default_factory=dict, init=False)
    revisions: dict[tuple[int, str], Observation] = field(default_factory=dict, init=False)
    cursor: int = field(default=0, init=False)
    furthest: int = field(default=-1, init=False)
    reported_gap: int | None = field(default=None, init=False)
    session_id: str | None = field(default=None, init=False)
    context_keys: tuple[str, ...] = field(default=(), init=False)
    context_cursor: int = field(default=0, init=False)
    eligible_contexts: list[Context] = field(default_factory=list, init=False)
    used_corrections: set[str] = field(default_factory=set, init=False)
    context: Context | None = field(default=None, init=False)
    reference: Bar | None = field(default=None, init=False)
    reference_slot: str | None = field(default=None, init=False)
    armed: bool = field(default=False, init=False)
    prior_attempt: tuple[int, Attempt] | None = field(default=None, init=False)
    quality: Availability = field(default=Availability.MEASURED, init=False)
    pending: list[Pending] = field(default_factory=list, init=False)

    def run(
        self, observations: Iterable[Observation], gaps: Iterable[Gap], cutoff: datetime
    ) -> None:
        arrivals = [
            (obs.knowledge_at, 0, obs) for obs in observations if obs.knowledge_at <= cutoff
        ]
        arrivals.extend((gap.declared_at, 1, gap) for gap in gaps if gap.declared_at <= cutoff)
        arrivals.sort(key=lambda item: (item[0], item[1], item[2].slot_id, _input_key(item[2])))
        for now, batch in groupby(arrivals, key=lambda item: item[0]):
            for _, _, item in batch:
                self.receive(now, item)
            while self.cursor in self.accepted:
                self.consume(self.slots[self.cursor], self.accepted[self.cursor], now)
                self.cursor += 1
            if self.cursor < self.furthest and self.reported_gap != self.cursor:
                self.reported_gap = self.cursor
                self.events.append(
                    Diagnostic(*self.fields(self.slots[self.cursor], now), "gap_pending")
                )

    def receive(self, now: datetime, item: Input) -> None:
        index = self.indices.get(item.slot_id)
        if index is None:
            raise ValueError(f"Unknown scheduled slot {item.slot_id}")
        slot = self.slots[index]
        if now < slot.closes:
            raise ValueError(f"Scheduled slot {item.slot_id} cannot resolve before close")
        previous = self.accepted.get(index)
        if isinstance(item, Observation):
            if item.bar.close_time != slot.closes:
                raise ValueError(f"Observation close does not match slot {item.slot_id}")
            self.validate_grid(item.bar)
            key = (index, item.revision)
            if key in self.revisions:
                if self.revisions[key] != item:
                    raise ValueError(f"Conflicting observation for slot/revision {key}")
                return
            self.revisions[key] = item
            if isinstance(previous, Observation):
                if previous.knowledge_at == now:
                    raise ValueError(
                        f"Multiple first revisions at the same time for {item.slot_id}"
                    )
                self.events.append(
                    Diagnostic(slot.id, now, None, None, None, "revision_ignored", item.revision)
                )
                return
            if isinstance(previous, Gap):
                self.events.append(
                    Diagnostic(slot.id, now, None, None, None, "late_after_gap", item.revision)
                )
                return
        elif previous is not None:
            return
        self.accepted[index] = item
        self.furthest = max(self.furthest, index)

    def validate_grid(self, bar: Bar) -> None:
        tick = self.policy.tick_size
        if tick is not None and any(
            Decimal(str(price)) % tick != 0 for price in (bar.open, bar.high, bar.low, bar.close)
        ):
            raise ValueError("OHLC price is off the declared tick grid")

    def fields(self, slot: Slot, now: datetime) -> tuple:
        context = self.context
        if context is None:
            return slot.id, now, None, None, None
        return slot.id, now, context.correction_id, context.side, context.id

    def boundary(
        self, slot: Slot, now: datetime, kind: BoundaryKind, reason: str, *, at_close: bool = False
    ) -> None:
        self.events.append(
            Boundary(*self.fields(slot, now), kind, reason, slot.closes if at_close else slot.opens)
        )

    def clear(self, slot: Slot, now: datetime, reason: str) -> None:
        for item in self.pending:
            self.events.append(evidence(item, slot, now, EntryStatus.CASE_CANCELLED, reason=reason))
        self.pending.clear()
        self.context = None
        self.reference = None
        self.reference_slot = None
        self.armed = False
        self.prior_attempt = None
        self.quality = Availability.MEASURED

    def context_at_open(self, slot: Slot) -> tuple[Context, ...]:
        while self.context_cursor < len(self.contexts):
            item = self.contexts[self.context_cursor]
            if _context_ready(item)[0] > slot.opens:
                break
            self.context_cursor += 1
            if not self.eligible_contexts:
                self.eligible_contexts.append(item)
            elif item.effective_from > self.eligible_contexts[0].effective_from:
                self.eligible_contexts = [item]
            elif item.effective_from == self.eligible_contexts[0].effective_from:
                self.eligible_contexts.append(item)
        return tuple(sorted(self.eligible_contexts, key=lambda item: item.id))

    def prepare(self, slot: Slot, now: datetime, skip: bool) -> None:
        session_reset = (
            self.policy.session == SessionHandling.RESET
            and self.session_id is not None
            and self.session_id != slot.session_id
        )
        self.session_id = slot.session_id
        selected = self.context_at_open(slot)
        keys = tuple(item.id for item in selected)
        changed = keys != self.context_keys
        self.context_keys = keys
        semantics = {_context_semantics(item) for item in selected}
        incoming = selected[0] if selected and len(semantics) == 1 else None
        market_reason = self.market_reason(changed, semantics, incoming)
        if session_reset and incoming is not None and incoming.side is not None:
            # Fresh qualification of a new session alone is not a second reset.
            market_reason = None

        if session_reset:
            self.boundary(slot, now, BoundaryKind.SESSION, "session_changed")
        if market_reason is not None:
            self.boundary(slot, now, BoundaryKind.MARKET_STRUCTURE, market_reason)
        if skip:
            item = self.accepted[self.cursor]
            assert isinstance(item, Gap)
            self.boundary(slot, now, BoundaryKind.DATA_QUALITY, item.reason, at_close=True)
        if session_reset or market_reason is not None or skip:
            self.clear(slot, now, market_reason or ("data_gap" if skip else "session_changed"))

        if (
            changed
            and incoming is not None
            and incoming.side is not None
            and not skip
            and self.context is None
        ):
            assert incoming.correction_id is not None
            if incoming.correction_id in self.used_corrections:
                self.events.append(Diagnostic(*self.fields(slot, now), "reused_correction_id"))
            else:
                self.used_corrections.add(incoming.correction_id)
                self.context = incoming
                self.quality = max(item.availability for item in selected)
                self.armed = True

    def market_reason(self, changed: bool, semantics: set, incoming: Context | None) -> str | None:
        if changed:
            if len(semantics) > 1:
                return "conflicting_context"
            if incoming is not None and incoming.side is None and self.used_corrections:
                return incoming.reason
            if self.context is not None:
                if incoming is not None and _context_semantics(incoming) == _context_semantics(
                    self.context
                ):
                    return None
                return incoming.reason if incoming is not None else "context_withdrawn"
        return None

    def consume(self, slot: Slot, item: Input, now: datetime) -> None:
        self.prepare(slot, now, skip=isinstance(item, Gap))
        if not isinstance(item, Observation) or self.context is None:
            return
        bar = item.bar
        side = self.context.side
        assert side is not None
        self.quality = max(self.quality, item.availability)
        self.evaluate_entries(slot, item, now)
        if self.reference is not None:
            prior = self.reference
            self.record_opening_gap(slot, bar, prior, now)
            if bar.high > prior.high and bar.low < prior.low:
                assert self.reference_slot is not None
                self.events.append(
                    Ambiguity(
                        *self.fields(slot, now),
                        BoundaryKind.AMBIGUITY,
                        "dual_strict_outside",
                        slot.closes,
                        self.reference_slot,
                        Decimal(str(bar.high)),
                        Decimal(str(bar.low)),
                        self.policy.allow_ambiguous_research,
                    )
                )
                if self.anchor_crossed(side, bar):
                    self.anchor_reset(slot, now)
                else:
                    self.clear(slot, now, "dual_strict_outside")
                return
            current, previous = side.extreme(bar), side.extreme(prior)
            if self.armed and side.beyond(current, previous):
                self.record_attempt(slot, now, side, item.revision, current, previous)
                self.armed = False
            elif side.beyond(previous, current):
                self.armed = True

        if self.anchor_crossed(side, bar):
            self.anchor_reset(slot, now)
            return

        self.reference, self.reference_slot = bar, slot.id
        if self.armed:
            candidate = self.candidate(slot, now, side, item)
            self.events.append(candidate)
            self.pending.append(Pending(candidate))

    def anchor_reset(self, slot: Slot, now: datetime) -> None:
        self.boundary(
            slot, now, BoundaryKind.MARKET_STRUCTURE, "anchor_close_through", at_close=True
        )
        self.clear(slot, now, "anchor_close_through")

    def anchor_crossed(self, side: Side, bar: Bar) -> bool:
        assert self.context is not None
        anchor = self.context.anchor
        return (
            self.policy.close_through_anchor
            and anchor is not None
            and side.beyond(Decimal(str(bar.close)), anchor)
        )

    def record_opening_gap(self, slot: Slot, bar: Bar, prior: Bar, now: datetime) -> None:
        if bar.open > prior.high or bar.open < prior.low:
            self.events.append(
                OpeningGap(
                    *self.fields(slot, now),
                    Decimal(str(bar.open)),
                    Decimal(str(prior.high)),
                    Decimal(str(prior.low)),
                )
            )

    def candidate(self, slot: Slot, now: datetime, side: Side, item: Observation) -> Candidate:
        delay = self.policy.processing_delay
        bar = item.bar
        return Candidate(
            *self.fields(slot, now),
            item.revision,
            self.threshold(side, side.extreme(bar)),
            side.opposite(bar) if self.policy.opposite_extreme_invalidation else None,
            None if delay is None else now + delay,
            self.quality,
        )

    def threshold(self, side: Side, price: Decimal) -> Decimal | None:
        tick = self.policy.tick_size
        if tick is None:
            return None
        level = price + tick if side == Side.HIGH else price - tick
        # The Phase 1 contract admits only strictly positive recorded prices.
        return level if level > 0 else None

    def evaluate_entries(self, slot: Slot, item: Observation, now: datetime) -> None:
        deferred = []
        for pending in self.pending:
            event = assess(pending, slot, item, now, self.policy)
            self.events.append(event)
            if (
                self.policy.signal_window == SignalWindow.FIRST_ELIGIBLE_WITHIN_TWO
                and pending.skipped_known_at is None
                and event.status in (EntryStatus.LATE, EntryStatus.ORDERING_UNKNOWN)
            ):
                if event.reached_threshold or event.reached_invalidation:
                    deferred_reason = (
                        "earlier_trigger" if event.reached_threshold else ("earlier_invalidation")
                    )
                    self.events.append(
                        evidence(
                            pending,
                            slot,
                            now,
                            EntryStatus.WITHDRAWN,
                            revision=item.revision,
                            quality=event.availability,
                            reached=event.reached_threshold,
                            adverse=event.reached_invalidation,
                            reason=deferred_reason,
                        )
                    )
                else:
                    deferred.append(Pending(pending.candidate, now, event.availability))
        self.pending = deferred

    def record_attempt(
        self,
        slot: Slot,
        now: datetime,
        side: Side,
        revision: str,
        extreme: Decimal,
        reference: Decimal,
    ) -> None:
        assert self.reference_slot is not None
        threshold = self.threshold(side, reference)
        ordinal, relation = 1, None
        if self.prior_attempt is not None:
            index, old = self.prior_attempt
            ordinal = old.ordinal + 1
            relation = AttemptRelation(
                old.ordinal,
                old.slot_id,
                old.threshold,
                old.extreme,
                self.cursor - index,
                slot.closes - old.close_time,
                None if threshold is None or old.threshold is None else threshold - old.threshold,
                extreme - old.extreme,
            )
        attempt = Attempt(
            *self.fields(slot, now),
            self.reference_slot,
            revision,
            ordinal,
            slot.closes,
            threshold,
            extreme,
            self.quality,
            relation,
        )
        self.events.append(attempt)
        self.prior_attempt = self.cursor, attempt


def _input_key(item: Input) -> str:
    return item.revision if isinstance(item, Observation) else item.reason


def _context_semantics(item: Context) -> tuple:
    return item.qualification, item.correction_id, item.anchor


def _context_ready(item: Context) -> tuple[datetime, str]:
    return max(item.effective_from, item.available_at), item.id
