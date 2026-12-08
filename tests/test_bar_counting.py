"""Causality, replay, precision and event-contract tests for bar counting."""

from dataclasses import FrozenInstanceError, replace
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal, localcontext

import pytest

from price_action_lab.data.aggregation import Timeframe
from price_action_lab.data.models import Bar, Exchange
from price_action_lab.data.sessions import Calendar, Segment, Session
from price_action_lab.patterns.bar_counting import calendar_slots, detect
from price_action_lab.patterns.counting_models import (
    Ambiguity,
    Attempt,
    Availability,
    Boundary,
    BoundaryKind,
    Candidate,
    Context,
    Diagnostic,
    EntryEvidence,
    EntryStatus,
    Gap,
    Observation,
    OpeningGap,
    Policy,
    Provenance,
    Qualification,
    SessionHandling,
    Side,
    SignalWindow,
    Slot,
)

T0 = datetime(2024, 1, 1, tzinfo=timezone.utc)
PROVENANCE = Provenance(
    "synthetic",
    "1",
    "test-content",
    "TEST",
    "1m",
    "test-calendar",
    "test-context",
    "synthetic arrivals set by the test",
)
POLICY = Policy(tick_size=Decimal(1), processing_delay=timedelta(0), ready_first_at_equal_open=True)
BASE = (9, 10, 7, 8)
UP = (9, 11, 8, 10)
PAUSE = (9, 10, 8, 9)


def at(seconds):
    return T0 + timedelta(seconds=seconds)


def tape(rows, *, delays=None, sessions=None, availability=Availability.MEASURED):
    delays = delays or {}
    sessions = sessions or ("regular",) * len(rows)
    slots, observations = [], []
    for index, (row, session) in enumerate(zip(rows, sessions), 1):
        slot = Slot(str(index), at(60 * (index - 1)), at(60 * index), session)
        slots.append(slot)
        if row is not None:
            ready = slot.closes + timedelta(seconds=delays.get(index, 0))
            observations.append(
                Observation(
                    slot.id,
                    Bar(slot.closes, ready, *row, 10),
                    "v1",
                    availability,
                    received_at=ready if availability == Availability.UNKNOWN else None,
                )
            )
    return slots, observations


def qualify(
    index=1,
    *,
    kind=Qualification.BULL_PULLBACK,
    ready=None,
    id_=None,
    correction=None,
    anchor=None,
    reason="context_changed",
    availability=Availability.MEASURED,
):
    opens = 60 * (index - 1)
    return Context(
        id_ or f"ctx-{index}",
        at(opens),
        at(opens if ready is None else ready),
        kind,
        (correction or f"corr-{index}") if kind is not None else None,
        reason,
        availability,
        anchor,
    )


def replay(slots, observations, *, contexts=None, as_of=10_000, policy=POLICY, gaps=()):
    return detect(
        slots,
        observations,
        [qualify()] if contexts is None else contexts,
        as_of=at(as_of),
        policy=policy,
        provenance=PROVENANCE,
        gaps=gaps,
    )


def events(result, event_type):
    return [event for event in result.events if isinstance(event, event_type)]


def mirror(rows):
    return [(40 - open_, 40 - low, 40 - high, 40 - close) for open_, high, low, close in rows]


def test_mirror_and_prior_attempt_prices_and_time():
    rows = [BASE, (9, 13, 8, 12), (10, 11, 8, 9), (10, 12, 9, 11)]
    bullish = replay(*tape(rows))
    bearish = replay(*tape(mirror(rows)), contexts=[qualify(kind=Qualification.BEAR_PULLBACK)])
    high = events(bullish, Attempt)
    low = events(bearish, Attempt)
    assert [
        (attempt.slot_id, attempt.label, attempt.extreme, attempt.threshold) for attempt in high
    ] == [
        ("2", "H1", Decimal(13), Decimal(11)),
        ("4", "H2", Decimal(12), Decimal(12)),
    ]
    assert [
        (attempt.slot_id, attempt.label, attempt.extreme, attempt.threshold) for attempt in low
    ] == [
        ("2", "L1", Decimal(27), Decimal(29)),
        ("4", "L2", Decimal(28), Decimal(28)),
    ]
    h_rel, l_rel = high[1].previous, low[1].previous
    assert h_rel.elapsed_slots == l_rel.elapsed_slots == 2
    assert h_rel.elapsed_time == l_rel.elapsed_time == timedelta(minutes=2)
    assert h_rel.ordinal == l_rel.ordinal == 1 and h_rel.slot_id == l_rel.slot_id == "2"
    assert (h_rel.threshold, h_rel.extreme, h_rel.threshold_change, h_rel.extreme_change) == (
        Decimal(11),
        Decimal(13),
        Decimal(1),
        Decimal(-1),
    )
    assert (l_rel.threshold_change, l_rel.extreme_change) == (Decimal(-1), Decimal(1))
    assert [item.status for item in events(bullish, EntryEvidence)] == [
        item.status for item in events(bearish, EntryEvidence)
    ]


def test_prefix_invariance_including_unknown_prior_slot_and_late_context():
    slots, obs = tape([BASE, UP, PAUSE, UP, PAUSE, UP], delays={2: 80})
    context_switch = qualify(4, kind=Qualification.RANGE_BOTTOM, ready=241)
    revisions = [
        replace(obs[1], revision="v2", bar=replace(obs[1].bar, available_at=at(365), high=12))
    ]
    full = replay(slots, obs + revisions, contexts=[qualify(), context_switch])
    for t in (0, 60, 119, 120, 180, 199, 200, 239, 240, 241, 300, 360, 365):
        known = replay(slots, obs + revisions, contexts=[qualify(), context_switch], as_of=t)
        arrived = [item for item in obs + revisions if item.bar.available_at <= at(t)]
        context_feed = [item for item in (qualify(), context_switch) if item.available_at <= at(t)]
        supplied = replay(
            [slot for slot in slots if slot.opens <= at(t)], arrived, contexts=context_feed, as_of=t
        )
        assert known.events == supplied.events
        assert known.events == tuple(item for item in full.events if item.available_at <= at(t))
    pending = events(replay(slots, obs, as_of=180), Diagnostic)
    assert [(item.slot_id, item.reason) for item in pending] == [("2", "gap_pending")]
    assert not events(replay(slots, obs, as_of=199), Attempt)
    assert events(replay(slots, obs, as_of=200), Attempt)[0].available_at == at(200)


def test_repeatability_input_order_immutability_and_policy_binding():
    slots, obs = tape([BASE, UP, PAUSE, UP], delays={2: 80})
    first = replay(slots, obs, contexts=[qualify(), qualify(4, ready=900)])
    second = replay(slots, obs[::-1] + [obs[2]], contexts=[qualify(4, ready=900), qualify()])
    assert first == second
    assert first.policy == POLICY and first.detector_version == "bar-counting/0.2.0"
    attempt = events(first, Attempt)[0]
    with pytest.raises(FrozenInstanceError):
        attempt.ordinal = 100
    with pytest.raises(FrozenInstanceError):
        first.events = ()


def test_late_and_revised_values_cannot_rewrite_emissions():
    slots, obs = tape([BASE, UP, None, PAUSE, UP])
    late_bar = Observation("3", Bar(at(180), at(400), *PAUSE, 10), "late", Availability.MEASURED)
    revision = replace(obs[1], bar=replace(obs[1].bar, available_at=at(390), high=13), revision="2")
    contexts = [qualify(), qualify(4)]
    gaps = [Gap("3", at(185), "provider_gap")]
    before = replay(slots, obs, contexts=contexts, gaps=gaps, as_of=375)
    after = replay(slots, [*obs, revision, late_bar, late_bar], contexts=contexts, gaps=gaps)
    assert before.events == after.events[:-2]
    assert [(e.slot_id, e.reason, e.revision) for e in after.events[-2:]] == [
        ("2", "revision_ignored", "2"),
        ("3", "late_after_gap", "late"),
    ]
    assert [(e.slot_id, e.ordinal, e.observation_revision) for e in events(after, Attempt)] == [
        ("2", 1, "v1"),
        ("5", 1, "v1"),
    ]


def test_future_invalid_observation_cannot_poison_an_earlier_cutoff():
    slots, obs = tape([BASE, UP])
    invalid_later = replace(
        obs[1], revision="bad", bar=replace(obs[1].bar, high=11.25, available_at=at(200))
    )
    assert replay(slots, obs, as_of=199) == replay(slots, obs + [invalid_later], as_of=199)
    with pytest.raises(ValueError, match="off the declared tick grid"):
        replay(slots, obs + [invalid_later], as_of=200)


def test_simultaneous_session_context_and_data_quality_resets_are_distinct():
    slots, obs = tape([BASE, UP, None, PAUSE, UP], sessions=("a", "a", "b", "b", "b"))
    result = replay(
        slots,
        obs,
        contexts=[qualify(), qualify(3, kind=None, reason="new_leg"), qualify(4)],
        gaps=[Gap("3", at(180), "missing")],
        policy=replace(POLICY, session=SessionHandling.RESET),
    )
    assert [(e.slot_id, e.kind, e.reason) for e in events(result, Boundary)] == [
        ("3", BoundaryKind.SESSION, "session_changed"),
        ("3", BoundaryKind.MARKET_STRUCTURE, "new_leg"),
        ("3", BoundaryKind.DATA_QUALITY, "missing"),
    ]
    assert [(item.slot_id, item.correction_id, item.label) for item in events(result, Attempt)] == [
        ("2", "corr-1", "H1"),
        ("5", "corr-4", "H1"),
    ]


@pytest.mark.parametrize("side", [Side.HIGH, Side.LOW])
def test_anchor_resolution_keeps_attempt_and_trigger_on_the_same_bar(side):
    rows = [BASE, UP, PAUSE, (9, 13, 8, 12)]
    kind, anchor = Qualification.BULL_PULLBACK, Decimal(11)
    if side == Side.LOW:
        rows = mirror(rows)
        kind, anchor = Qualification.BEAR_PULLBACK, Decimal(29)
    slots, obs = tape(rows, delays={4: 13})
    ctx = [qualify(kind=kind, anchor=anchor)]
    inactive = replay(slots, obs, contexts=ctx)
    assert not events(inactive, Boundary)
    active = replay(slots, obs, contexts=ctx, policy=replace(POLICY, close_through_anchor=True))
    on_reset = [event for event in active.events if event.slot_id == "4"]
    assert [type(event) for event in on_reset] == [EntryEvidence, Attempt, Boundary]
    trigger, attempt, reset = on_reset
    assert trigger.status == EntryStatus.TRIGGER
    assert attempt.label == f"{side.value}2"
    assert reset.reason == "anchor_close_through"
    assert reset.effective_at == at(240)
    assert all(event.available_at == at(253) for event in on_reset)
    assert not any(
        event.slot_id == "4"
        for event in replay(
            slots, obs, contexts=ctx, policy=replace(POLICY, close_through_anchor=True), as_of=252
        ).events
    )


def test_equal_inside_and_dual_strict_outside_have_separate_effects():
    rows = [BASE, UP, (10, 11, 8, 9), (9, 10, 8, 9), (11, 12, 7, 10)]
    args = tape(rows)
    default = replay(*args)
    assert [item.label for item in events(default, Attempt)] == ["H1"]
    (ambiguous,) = events(default, Ambiguity)
    assert (ambiguous.slot_id, ambiguous.reference_slot_id) == ("5", "4")
    assert not ambiguous.permitted_for_ambiguous_research
    trigger = next(item for item in events(default, EntryEvidence) if item.slot_id == "5")
    assert trigger.status == EntryStatus.OPENING_TRIGGER and trigger.opening_price == Decimal(11)
    (gap,) = events(default, OpeningGap)
    assert gap.slot_id == "5" and gap.previous_high == Decimal(10)
    opt_in = replay(*args, policy=replace(POLICY, allow_ambiguous_research=True))
    assert events(opt_in, Ambiguity)[0].permitted_for_ambiguous_research
    assert events(opt_in, Attempt) == events(default, Attempt)


def test_count_extends_to_twenty_without_displaying_standard_h5():
    args = tape([BASE] + [UP, PAUSE] * 19 + [UP])
    result = replay(*args)
    attempts = events(result, Attempt)
    assert [item.ordinal for item in attempts] == list(range(1, 21))
    assert [item.label for item in attempts] == ["H1", "H2", "H3", "H4"] + [None] * 16
    assert attempts[-1].display_label(extended=True) == "H20"
    assert attempts[-1].previous.ordinal == 19
    assert attempts[-1].previous.elapsed_slots == 2


def test_unknown_conflicting_and_repeated_context():
    args = tape([BASE, UP, BASE, UP])
    assert not events(replay(*args, contexts=[]), Attempt)
    conflict = qualify(id_="conflict", correction="corr-1", kind=Qualification.RANGE_TOP)
    result = replay(*args, contexts=[qualify(), conflict, qualify(3)])
    assert [(e.slot_id, e.reason) for e in events(result, Boundary)] == [
        ("1", "conflicting_context")
    ]
    assert [(e.slot_id, e.label) for e in events(result, Attempt)] == [("4", "H1")]
    repeated = qualify(3, correction="corr-1")
    assert replay(*args, contexts=[qualify(), repeated]).events == replay(*args).events


@pytest.mark.parametrize(
    ("availability", "policy", "status"),
    [
        (Availability.MEASURED, Policy(tick_size=Decimal(1)), EntryStatus.UNVERIFIED_AVAILABILITY),
        (
            Availability.MEASURED,
            replace(POLICY, ready_first_at_equal_open=False),
            EntryStatus.ORDERING_UNKNOWN,
        ),
        (
            Availability.MEASURED,
            replace(POLICY, processing_delay=timedelta(microseconds=1)),
            EntryStatus.LATE,
        ),
        (Availability.ASSUMED, POLICY, EntryStatus.UNVERIFIED_AVAILABILITY),
        (
            Availability.ASSUMED,
            replace(POLICY, allow_assumed_availability=True),
            EntryStatus.TRIGGER,
        ),
        (
            Availability.UNKNOWN,
            replace(POLICY, allow_assumed_availability=True),
            EntryStatus.UNVERIFIED_AVAILABILITY,
        ),
    ],
)
def test_availability_quality_is_preserved_with_structural_labels(availability, policy, status):
    result = replay(*tape([BASE, UP], availability=availability), policy=policy)
    (attempt,) = events(result, Attempt)
    (entry,) = events(result, EntryEvidence)
    assert attempt.label == "H1" and attempt.availability == availability
    assert entry.reached_threshold and entry.status == status and entry.availability == availability


def test_context_availability_is_a_candidate_dependency():
    result = replay(*tape([BASE, UP]), contexts=[qualify(availability=Availability.UNKNOWN)])
    assert events(result, Attempt)[0].label == "H1"
    assert events(result, Candidate)[0].availability == Availability.UNKNOWN
    assert events(result, EntryEvidence)[0].status == EntryStatus.UNVERIFIED_AVAILABILITY


def test_price_grid_is_exact_and_independent_of_ambient_precision():
    rows = [(100.00, 100.05, 99.90, 99.95), (100.05, 100.10, 99.95, 100.05)]
    args = tape(rows)
    with localcontext() as ctx:
        ctx.prec = 3
        result = replay(*args, policy=replace(POLICY, tick_size=Decimal("0.05")))
    (attempt,) = events(result, Attempt)
    assert attempt.threshold == Decimal("100.10")
    assert attempt.extreme == Decimal("100.1")
    assert events(result, EntryEvidence)[0].status == EntryStatus.TRIGGER
    bad = tape([rows[0], (100.05, 100.100000001, 99.95, 100.05)])
    with pytest.raises(ValueError, match="tick grid"):
        replay(*bad, policy=replace(POLICY, tick_size=Decimal("0.05")))
    unknown_grid = replay(*args, policy=replace(POLICY, tick_size=None))
    assert events(unknown_grid, Attempt)[0].label == "H1"
    assert events(unknown_grid, EntryEvidence)[0].status == EntryStatus.NO_TICK


def test_two_slot_research_variant_requires_earlier_evidence_known_by_open():
    args = tape([BASE, PAUSE, UP], delays={1: 15, 2: 5})
    baseline = replay(*args)
    alternate = replay(
        *args, policy=replace(POLICY, signal_window=SignalWindow.FIRST_ELIGIBLE_WITHIN_TWO)
    )
    assert events(baseline, Attempt) == events(alternate, Attempt)
    assert [(e.signal_slot_id, e.slot_id, e.status) for e in events(alternate, EntryEvidence)] == [
        ("1", "2", EntryStatus.LATE),
        ("1", "3", EntryStatus.LATE),
        ("2", "3", EntryStatus.LATE),
        ("2", "3", EntryStatus.WITHDRAWN),
    ]


def test_unknown_exact_value_availability_requires_conservative_receipt():
    slots, obs = tape([BASE, UP])
    with pytest.raises(ValueError, match="conservative receipt"):
        replace(obs[1], availability=Availability.UNKNOWN)
    delayed = replace(obs[1], availability=Availability.UNKNOWN, received_at=at(500))
    assert not events(replay(slots, [obs[0], delayed], as_of=499), Attempt)
    (attempt,) = events(replay(slots, [obs[0], delayed], as_of=500), Attempt)
    assert attempt.label == "H1" and attempt.available_at == at(500)
    assert attempt.availability == Availability.UNKNOWN


def test_calendar_slots_use_actual_opens_across_breaks_and_short_bins():
    day = date(2024, 1, 1)
    exchange = Exchange("TEST", "UTC")
    calendar = Calendar(
        exchange,
        "synthetic",
        "1",
        day,
        day,
        (Session(day, (Segment(at(0), at(420)), Segment(at(600), at(900)))),),
    )
    assert [(slot.opens, slot.closes) for slot in calendar_slots(calendar, Timeframe.M5)] == [
        (at(0), at(300)),
        (at(300), at(420)),
        (at(600), at(900)),
    ]
    (daily,) = calendar_slots(calendar, Timeframe.DAILY)
    assert daily.opens == at(0) and daily.closes == at(900)
