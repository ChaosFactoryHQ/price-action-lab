"""Regression oracles transcribed from the independent review, not the detector."""

import json
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path

import pytest

from price_action_lab.data.models import Bar
from price_action_lab.patterns.bar_counting import detect
from price_action_lab.patterns.counting_models import (
    Attempt,
    Availability,
    Boundary,
    Candidate,
    Context,
    Diagnostic,
    EntryEvidence,
    Gap,
    Observation,
    Policy,
    Provenance,
    Qualification,
    SignalWindow,
    Slot,
)

FIXTURES = Path(__file__).parent / "fixtures"
DATA = json.loads((FIXTURES / "bar_counting_reviewed.json").read_text())
EPOCH = datetime(2024, 1, 1, tzinfo=timezone.utc)


def at(seconds):
    return EPOCH + timedelta(seconds=seconds)


def inputs(case):
    slots, observations, contexts, gaps = [], [], [], []
    session, opens = 1, 0
    changes = {event["bar"]: event for event in case.get("events", [])}
    if case["context"] != "neutral" and "context" not in changes.get(1, {}):
        changes[1] = changes.get(1, {}) | {"context": case["context"], "new_correction": True}
    policies = case.get("policies", {})
    for index, ohlc in enumerate(case["bars"], 1):
        event = changes.get(index, {})
        opens = event.get("start_s", opens)
        closes = opens + 60
        session += int(bool(event.get("new_session")))
        slot_id = f"B{index}"
        slots.append(Slot(slot_id, at(opens), at(closes), str(session)))
        if ohlc is not None:
            ready = closes + event.get("availability_delay_s", 0)
            observations.append(
                Observation(
                    slot_id, Bar(at(closes), at(ready), *ohlc, 100), "1", Availability.MEASURED
                )
            )
        if "declare_missing_at_s" in event:
            gaps.append(Gap(slot_id, at(event["declare_missing_at_s"]), "declared_missing"))
        if "context" in event or "end_correction" in event:
            kind = event.get("context", "neutral")
            qualified = None if kind == "neutral" else Qualification(kind)
            anchor = policies.get("anchor_price")
            contexts.append(
                Context(
                    f"ctx-{index}",
                    at(opens),
                    at(event.get("available_s", opens)),
                    qualified,
                    f"correction-{index}" if qualified is not None else None,
                    event.get("end_correction", event.get("reason", "correction_changed")),
                    Availability.MEASURED,
                    Decimal(anchor) if anchor is not None else None,
                )
            )
        opens = closes

    policy = Policy(
        tick_size=Decimal(1),
        session=policies.get("session", "carry"),
        close_through_anchor=policies.get("anchor") == "close_through",
        opposite_extreme_invalidation=policies.get("invalidation") == "opposite_extreme",
        ready_first_at_equal_open=policies.get("equal_open") != "unknown",
        signal_window=(
            SignalWindow.FIRST_ELIGIBLE_WITHIN_TWO
            if policies.get("signal_window") == "first_eligible_within_two"
            else SignalWindow.NEXT
        ),
        processing_delay=timedelta(0),
    )
    provenance = Provenance(
        case["id"],
        DATA["fixture_version"],
        "fixture",
        "SYNTHETIC",
        "1m",
        "review-calendar",
        "review-context",
        "synthetic fixture explicitly declares availability",
    )
    return slots, observations, contexts, gaps, policy, provenance


@pytest.mark.parametrize("case", DATA["cases"], ids=lambda item: item["id"])
def test_reviewed_regression_cases(case):
    slots, obs, contexts, gaps, policy, provenance = inputs(case)
    result = detect(
        slots, obs, contexts, gaps=gaps, policy=policy, provenance=provenance, as_of=at(100_000)
    )
    assert result.provenance == provenance
    actual = [event for event in result.events if isinstance(event, Attempt)]
    expected = case["expected"]
    assert [(e.slot_id, e.signal_slot_id, e.side.value, e.ordinal) for e in actual] == [
        (f"B{e['bar']}", f"B{e['signal']}", e["side"], e["ordinal"]) for e in expected["attempts"]
    ]
    for attempt, wanted in zip(actual, expected["attempts"]):
        moment = wanted.get("known_s")
        if moment is not None:
            assert attempt.available_at == at(moment)
        candidates = [
            event
            for event in result.events
            if isinstance(event, Candidate) and event.slot_id == attempt.signal_slot_id
        ]
        (candidate,) = candidates
        assert candidate.available_at <= attempt.available_at
        assert candidate.threshold == attempt.threshold
        assert candidate.correction_id == attempt.correction_id
        assert attempt.label == (
            f"{wanted['side']}{wanted['ordinal']}" if wanted["ordinal"] <= 4 else None
        )
        assert attempt.display_label(extended=True) == f"{wanted['side']}{wanted['ordinal']}"
    assert [
        (e.slot_id, e.kind.value, e.reason) for e in result.events if isinstance(e, Boundary)
    ] == [(f"B{index}", kind, reason) for index, kind, reason in expected["boundaries"]]
    assert [
        (e.slot_id, e.reason, int((e.available_at - EPOCH).total_seconds()))
        for e in result.events
        if isinstance(e, Diagnostic)
    ] == [(f"B{index}", reason, time) for index, reason, time in expected["diagnostics"]]
    entries = {
        (e.signal_slot_id, e.slot_id, e.status.value)
        for e in result.events
        if isinstance(e, EntryEvidence)
    }
    assert {
        (f"B{signal}", f"B{bar}", status) for signal, bar, status in expected["entries"]
    } <= entries


def test_reviewed_fixture_inventory():
    original = DATA["cases"][:58]
    assert DATA["synthetic"]
    assert [case["id"] for case in original] == [f"BC-{i:02d}" for i in range(1, 59)]
    assert sum(len(case["bars"]) for case in original) == 241
    assert all(
        case["review_status"] in {"independently_reviewed", "reviewed_expectation_amended"}
        for case in original
    )
