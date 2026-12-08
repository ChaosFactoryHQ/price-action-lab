"""Adapt snapshot data and dashboard context to the Phase 2 detector."""

import csv
import hashlib
import io
import json
from dataclasses import asdict, dataclass
from datetime import date, datetime, timedelta
from decimal import Decimal
from enum import Enum

from price_action_lab.data.aggregation import Timeframe, aggregate
from price_action_lab.data.dataset import Dataset
from price_action_lab.patterns.bar_counting import calendar_slots, detect
from price_action_lab.patterns.counting_models import (
    DETECTOR_VERSION,
    Ambiguity,
    Attempt,
    Availability,
    Boundary,
    Candidate,
    Context,
    EntryEvidence,
    EntryStatus,
    Gap,
    Observation,
    Policy,
    Provenance,
    Qualification,
    SessionHandling,
    Slot,
)

ELIGIBLE = {EntryStatus.TRIGGER, EntryStatus.OPENING_TRIGGER}
EXTRA_LAYERS = {
    "extended": "Extended raw counts",
    "candidate": "Candidate signal bars",
    "structure": "Confirmed structural markers",
    "trigger": "Eligible trigger observations",
    "ambiguity": "Ambiguous outside bars",
    "market_structure_reset": "Market-structure resets",
    "data_quality_reset": "Data-quality resets",
    "session_reset": "Session resets",
}


def _json_value(value):
    if isinstance(value, (date, datetime)):
        return value.isoformat()
    if isinstance(value, Decimal):
        return str(value)
    if isinstance(value, timedelta):
        return value.total_seconds()
    if isinstance(value, Enum):
        return value.value
    raise TypeError(f"Unsupported export value: {type(value).__name__}")


def digest(data) -> str:
    encoded = json.dumps(data, sort_keys=True, default=_json_value).encode()
    return hashlib.sha256(encoded).hexdigest()


def series_scope(dataset: Dataset, timeframe: Timeframe) -> dict:
    return {
        "dataset_id": dataset.provenance.dataset_id,
        "dataset_version": dataset.provenance.version,
        "dataset_checksum": digest(asdict(dataset)),
        "instrument": dataset.instrument.symbol,
        "exchange": dataset.instrument.exchange.code,
        "timeframe": timeframe.value,
        "calendar_version": dataset.calendar.version,
        "synthetic": dataset.provenance.synthetic,
    }


def retrospective_contexts(slots: tuple[Slot, ...], edits: list[dict]) -> tuple[Context, ...]:
    """Replay a hand-selected range as a hypothesis, never as certified historical knowledge."""
    contexts = []
    previous = None
    for slot in slots:
        edit = next(
            (
                item
                for item in reversed(edits)
                if item["start"] <= slot.id and (item["end"] is None or slot.id <= item["end"])
            ),
            None,
        )
        identity = edit["id"] if edit else None
        if identity == previous:
            continue
        previous = identity
        kind = edit["qualification"] if edit else None
        context_id = digest([identity, slot.id])
        contexts.append(
            Context(
                context_id,
                slot.opens,
                slot.opens,
                Qualification(kind) if kind else None,
                context_id if kind else None,
                "manual correction boundary" if kind else "manual neutral boundary",
                Availability.ASSUMED,
            )
        )
    return tuple(contexts)


@dataclass(frozen=True)
class PatternRun:
    scope: dict
    run_id: str
    rows: tuple[dict, ...]

    def visible(self, closes) -> tuple[dict, ...]:
        slots = {close.isoformat() for close in closes}
        return tuple(row for row in self.rows if row["slot_id"] in slots)


def pattern_run(
    dataset: Dataset,
    timeframe: Timeframe,
    scope: dict,
    preset: tuple[Context, ...],
    edits: list[dict] | None,
    *,
    demo_tick: Decimal | None = None,
) -> PatternRun:
    cutoff = dataset.provenance.retrieved_at
    slots = calendar_slots(dataset.calendar, timeframe)
    retrospective = edits is not None
    contexts = retrospective_contexts(slots, edits) if retrospective else preset
    context_version = digest(edits if retrospective else [asdict(ctx) for ctx in contexts])
    annotation_floor = max(
        (datetime.fromisoformat(edit["recorded_at"]) for edit in edits or []),
        default=None,
    )
    authored_demo = demo_tick is not None and dataset.provenance.synthetic
    policy = Policy(
        tick_size=demo_tick if authored_demo else None,
        session=SessionHandling.RESET if authored_demo else SessionHandling.CARRY,
        processing_delay=timedelta() if authored_demo and not retrospective else None,
        ready_first_at_equal_open=authored_demo and not retrospective,
        allow_assumed_availability=authored_demo and not retrospective,
    )
    origin = (
        "manual_retrospective"
        if retrospective
        else ("scripted_synthetic" if authored_demo else "snapshot")
    )
    scope = scope | {
        "context_version": context_version,
        "context_mode": origin,
        "detector_version": DETECTOR_VERSION,
        "policy_version": policy.version,
        "policy_fingerprint": digest(asdict(policy)),
        "policy_settings": json.loads(json.dumps(asdict(policy), default=_json_value)),
    }
    run_id = digest(scope)
    observations = tuple(
        Observation(
            item.bar.close_time.isoformat(),
            item.bar,
            dataset.provenance.version,
            Availability.ASSUMED if authored_demo else Availability.UNKNOWN,
            received_at=None if authored_demo else cutoff,
        )
        for item in aggregate(dataset, timeframe, as_of=cutoff)
    )
    present = {item.slot_id for item in observations}
    gaps = tuple(
        Gap(slot.id, slot.closes if authored_demo else cutoff, "scheduled candle missing")
        for slot in slots
        if slot.id not in present and slot.closes <= cutoff
    )
    provenance = Provenance(
        scope["dataset_id"],
        scope["dataset_version"],
        scope["dataset_checksum"],
        f"{scope['exchange']}:{scope['instrument']}",
        timeframe.value,
        scope["calendar_version"],
        context_version,
        "scripted synthetic opens and closes" if authored_demo else "versioned snapshot receipt",
    )
    result = detect(
        slots, observations, contexts, gaps=gaps, as_of=cutoff, policy=policy, provenance=provenance
    )
    context_by_id = {ctx.id: ctx for ctx in contexts}
    rows = tuple(
        event_row(event, context_by_id, scope, run_id, annotation_floor) for event in result.events
    )
    return PatternRun(scope, run_id, rows)


def event_row(event, contexts, scope, run_id, annotation_floor) -> dict:
    raw = asdict(event)
    if hasattr(event, "availability"):
        raw["availability"] = event.availability.name.lower()
    raw = json.loads(json.dumps(raw, default=_json_value))
    context = contexts.get(event.context_id)
    qualification = context.qualification.value if context and context.qualification else None
    standard, raw_label, layer = None, None, None
    if isinstance(event, Attempt):
        standard, raw_label = event.label, event.display_label(extended=True)
        layer = "structure"
    elif isinstance(event, Candidate):
        layer = "candidate"
    elif isinstance(event, EntryEvidence) and event.status in ELIGIBLE:
        layer = "trigger"
    elif isinstance(event, Ambiguity):
        layer = "ambiguity"
    elif isinstance(event, Boundary):
        layer = event.kind.value
    if annotation_floor is not None:
        raw["available_at"] = max(event.available_at, annotation_floor).isoformat()
        # Synthetic replay-clock values are not historical readiness statements.
        raw.pop("ready_at", None)
    return raw | {
        "event_id": digest([run_id, type(event).__name__, raw]),
        "run_id": run_id,
        "kind": type(event).__name__,
        "scope": scope,
        "label": standard,
        "raw_label": raw_label,
        "layer": layer,
        "context": qualification,
    }


def summary(rows, reviews) -> tuple[dict[str, int], int]:
    counts = dict.fromkeys(
        [f"{side}{n}" for side in ("H", "L") for n in range(1, 5)]
        + ["Extended attempts", "Ambiguous outside bars", "Eligible trigger observations"],
        0,
    )
    eligible = set()
    for row in rows:
        if row["kind"] == "Attempt":
            counts[row["label"] or "Extended attempts"] += 1
        elif row["layer"] in ("trigger", "ambiguity"):
            key = (
                "Eligible trigger observations"
                if row["layer"] == "trigger"
                else ("Ambiguous outside bars")
            )
            counts[key] += 1
        if row["layer"] in ("structure", "ambiguity", "trigger"):
            eligible.add(row["event_id"])
    verified = {
        review["proposal_id"]
        for review in reviews
        if review["action"] in ("Accept", "Reject", "Correct", "Mark ambiguous")
        and review["proposal_id"] in eligible
    }
    return counts, len(verified)


def export(rows, format_: str) -> str:
    if format_ == "JSON":
        return json.dumps(list(rows), indent=2, ensure_ascii=False)
    if format_ != "CSV":
        raise ValueError("Export format must be CSV or JSON")
    rows = tuple(row.get("scope", {}) | row for row in rows)
    output = io.StringIO()
    columns = list(dict.fromkeys(key for row in rows for key in row))
    if not columns:
        return "id\r\n"
    writer = csv.DictWriter(output, fieldnames=columns)
    writer.writeheader()
    for row in rows:
        writer.writerow({key: _csv_cell(value) for key, value in row.items()})
    return output.getvalue()


def _csv_cell(value):
    if isinstance(value, (dict, list)):
        return json.dumps(value, sort_keys=True, ensure_ascii=False)
    if isinstance(value, str) and value.lstrip().startswith(("=", "+", "-", "@")):
        return "'" + value
    if isinstance(value, str) and value.startswith(("\t", "\r", "\n")):
        return "'" + value
    return value
