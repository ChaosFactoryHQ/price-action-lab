"""Entry threshold evidence evaluated independently of structural pattern labels."""

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

from .counting_models import (
    Availability,
    Candidate,
    EntryEvidence,
    EntryStatus,
    Observation,
    Policy,
    Slot,
)


@dataclass(frozen=True)
class Pending:
    candidate: Candidate
    skipped_known_at: datetime | None = None
    skipped_availability: Availability = Availability.MEASURED


def evidence(
    pending: Pending,
    slot: Slot,
    known_at: datetime,
    status: EntryStatus,
    *,
    revision: str | None = None,
    quality: Availability | None = None,
    reached: bool | None = None,
    adverse: bool | None = None,
    opening: Decimal | None = None,
    reason: str | None = None,
) -> EntryEvidence:
    source = pending.candidate
    return EntryEvidence(
        slot.id,
        known_at,
        source.correction_id,
        source.side,
        source.context_id,
        source.slot_id,
        revision,
        source.threshold,
        source.invalidation,
        reached,
        adverse,
        status,
        source.availability if quality is None else quality,
        opening,
        reason,
    )


def assess(
    pending: Pending, slot: Slot, obs: Observation, known_at: datetime, policy: Policy
) -> EntryEvidence:
    source = pending.candidate
    side = source.side
    assert side is not None
    bar = obs.bar
    quality = max(source.availability, obs.availability, pending.skipped_availability)
    reaches = source.threshold is not None and side.reaches(side.extreme(bar), source.threshold)
    adverse = source.invalidation is not None and not side.beyond(
        side.opposite(bar), source.invalidation
    )
    status, opening = _status(
        pending, slot, policy, quality, Decimal(str(bar.open)), reaches, adverse
    )
    return evidence(
        pending,
        slot,
        known_at,
        status,
        revision=obs.revision,
        quality=quality,
        reached=None if source.threshold is None else reaches,
        adverse=None if source.invalidation is None else adverse,
        opening=opening,
    )


def _status(
    pending: Pending,
    slot: Slot,
    policy: Policy,
    quality: Availability,
    opening: Decimal,
    reaches: bool,
    adverse: bool,
) -> tuple[EntryStatus, Decimal | None]:
    source = pending.candidate
    side = source.side
    assert side is not None
    if source.threshold is None:
        return EntryStatus.NO_TICK, None
    if (
        source.ready_at is None
        or quality == Availability.UNKNOWN
        or (quality == Availability.ASSUMED and not policy.allow_assumed_availability)
    ):
        return EntryStatus.UNVERIFIED_AVAILABILITY, None
    ready = max(source.ready_at, pending.skipped_known_at or source.ready_at)
    if ready > slot.opens:
        return EntryStatus.LATE, None
    if ready == slot.opens and not policy.ready_first_at_equal_open:
        return EntryStatus.ORDERING_UNKNOWN, None
    if side.reaches(opening, source.threshold):
        return EntryStatus.OPENING_TRIGGER, opening
    if source.invalidation is not None and not side.beyond(opening, source.invalidation):
        return EntryStatus.INVALIDATED, opening
    if reaches and adverse:
        return EntryStatus.AMBIGUOUS, None
    if reaches:
        return EntryStatus.TRIGGER, None
    if adverse:
        return EntryStatus.INVALIDATED, None
    return EntryStatus.EXPIRED, None
