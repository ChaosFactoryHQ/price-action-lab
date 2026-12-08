"""Immutable inputs, policies and events for directional bar counting."""

from dataclasses import dataclass
from datetime import datetime, timedelta
from decimal import Decimal
from enum import Enum, IntEnum

from price_action_lab.data.models import Bar, utc

DETECTOR_VERSION = "bar-counting/0.2.0"


class Side(str, Enum):
    HIGH = "H"
    LOW = "L"

    def extreme(self, bar: Bar) -> Decimal:
        return Decimal(str(bar.high if self == Side.HIGH else bar.low))

    def opposite(self, bar: Bar) -> Decimal:
        return Decimal(str(bar.low if self == Side.HIGH else bar.high))

    def beyond(self, price: Decimal, reference: Decimal) -> bool:
        return price > reference if self == Side.HIGH else price < reference

    def reaches(self, price: Decimal, level: Decimal) -> bool:
        return price == level or self.beyond(price, level)


class Qualification(str, Enum):
    BULL_PULLBACK = "bull_pullback"
    RANGE_BOTTOM = "range_bottom"
    BEAR_PULLBACK = "bear_pullback"
    RANGE_TOP = "range_top"

    @property
    def side(self) -> Side:
        if self in (Qualification.BULL_PULLBACK, Qualification.RANGE_BOTTOM):
            return Side.HIGH
        return Side.LOW


class Availability(IntEnum):
    MEASURED = 0
    ASSUMED = 1
    UNKNOWN = 2


class SignalWindow(str, Enum):
    NEXT = "next-scheduled/v1"
    FIRST_ELIGIBLE_WITHIN_TWO = "first-eligible-within-two/v1"


class SessionHandling(str, Enum):
    CARRY = "carry"
    RESET = "reset"


@dataclass(frozen=True)
class Policy:
    version: str = "bar-counting-policy/0.2.0"
    tick_size: Decimal | None = None
    session: SessionHandling = SessionHandling.CARRY
    signal_window: SignalWindow = SignalWindow.NEXT
    close_through_anchor: bool = False
    opposite_extreme_invalidation: bool = False
    processing_delay: timedelta | None = None
    ready_first_at_equal_open: bool = False
    allow_assumed_availability: bool = False
    allow_ambiguous_research: bool = False

    def __post_init__(self) -> None:
        if not self.version.strip():
            raise ValueError("A versioned policy is required")
        if self.tick_size is not None:
            _price(self.tick_size)
        if self.processing_delay is not None and self.processing_delay < timedelta(0):
            raise ValueError("Processing delay cannot be negative")
        object.__setattr__(self, "session", SessionHandling(self.session))
        object.__setattr__(self, "signal_window", SignalWindow(self.signal_window))


def _price(value: Decimal) -> None:
    # This bound keeps arithmetic exact at the engine's fixed decimal precision, even
    # when combined with any finite price admitted by the Phase 1 float contract.
    if (
        not isinstance(value, Decimal)
        or not value.is_finite()
        or value <= 0
        or value.adjusted() > 325
        or value.as_tuple().exponent < -325
    ):
        raise ValueError("Expected a positive finite Decimal within the supported price precision")


@dataclass(frozen=True)
class Provenance:
    dataset_id: str
    dataset_version: str
    dataset_checksum: str
    instrument: str
    timeframe: str
    calendar_version: str
    context_version: str
    availability_source: str

    def __post_init__(self) -> None:
        if not all(value.strip() for value in vars(self).values()):
            raise ValueError("All detector provenance fields are required")


@dataclass(frozen=True)
class Slot:
    id: str
    opens: datetime
    closes: datetime
    session_id: str

    def __post_init__(self) -> None:
        object.__setattr__(self, "opens", utc(self.opens))
        object.__setattr__(self, "closes", utc(self.closes))
        if not self.id.strip() or not self.session_id.strip() or self.opens >= self.closes:
            raise ValueError("Slots require identities and positive duration")


@dataclass(frozen=True)
class Observation:
    slot_id: str
    bar: Bar
    revision: str
    availability: Availability = Availability.UNKNOWN
    received_at: datetime | None = None

    def __post_init__(self) -> None:
        if not self.revision.strip():
            raise ValueError("An observation revision is required")
        object.__setattr__(self, "availability", Availability(self.availability))
        if self.received_at is not None:
            receipt = utc(self.received_at)
            if receipt < self.bar.close_time:
                raise ValueError("Receipt of a finalized bar cannot precede its close")
            object.__setattr__(self, "received_at", receipt)
        if self.availability == Availability.UNKNOWN and self.received_at is None:
            raise ValueError("Unknown historical availability requires a conservative receipt")

    @property
    def knowledge_at(self) -> datetime:
        return max(self.bar.available_at, self.received_at or self.bar.available_at)


@dataclass(frozen=True)
class Gap:
    slot_id: str
    declared_at: datetime
    reason: str

    def __post_init__(self) -> None:
        object.__setattr__(self, "declared_at", utc(self.declared_at))
        if not self.reason.strip():
            raise ValueError("A gap declaration requires a reason")


@dataclass(frozen=True)
class Context:
    id: str
    effective_from: datetime
    available_at: datetime
    qualification: Qualification | None
    correction_id: str | None
    reason: str
    availability: Availability = Availability.UNKNOWN
    anchor: Decimal | None = None

    def __post_init__(self) -> None:
        object.__setattr__(self, "effective_from", utc(self.effective_from))
        object.__setattr__(self, "available_at", utc(self.available_at))
        object.__setattr__(self, "availability", Availability(self.availability))
        if not self.id.strip() or not self.reason.strip():
            raise ValueError("Context identity and reason are required")
        if self.qualification is not None:
            object.__setattr__(self, "qualification", Qualification(self.qualification))
            if not self.correction_id or not self.correction_id.strip():
                raise ValueError("Qualification requires a correction ID")
        if self.anchor is not None:
            _price(self.anchor)

    @property
    def side(self) -> Side | None:
        return self.qualification.side if self.qualification is not None else None


@dataclass(frozen=True)
class Event:
    slot_id: str
    available_at: datetime
    correction_id: str | None
    side: Side | None
    context_id: str | None


@dataclass(frozen=True)
class Candidate(Event):
    source_revision: str
    threshold: Decimal | None
    invalidation: Decimal | None
    ready_at: datetime | None
    availability: Availability


@dataclass(frozen=True)
class Attempt(Event):
    signal_slot_id: str
    observation_revision: str
    ordinal: int
    close_time: datetime
    threshold: Decimal | None
    extreme: Decimal
    availability: Availability
    previous: "AttemptRelation | None"

    @property
    def label(self) -> str | None:
        return self.display_label()

    def display_label(self, *, extended: bool = False) -> str | None:
        """Extended labels are optional overlay text, never standard H/L labels."""
        if self.ordinal <= 4 or extended:
            return f"{self.side.value}{self.ordinal}"
        return None


@dataclass(frozen=True)
class AttemptRelation:
    ordinal: int
    slot_id: str
    threshold: Decimal | None
    extreme: Decimal
    elapsed_slots: int
    elapsed_time: timedelta
    threshold_change: Decimal | None
    extreme_change: Decimal


class EntryStatus(str, Enum):
    TRIGGER = "trigger"
    OPENING_TRIGGER = "opening_trigger"
    INVALIDATED = "invalidated"
    EXPIRED = "expired"
    AMBIGUOUS = "ambiguous_trigger"
    CASE_CANCELLED = "cancelled"
    LATE = "late"
    ORDERING_UNKNOWN = "ordering_unknown"
    UNVERIFIED_AVAILABILITY = "unverified_availability"
    NO_TICK = "no_tick"
    WITHDRAWN = "withdrawn"


@dataclass(frozen=True)
class EntryEvidence(Event):
    signal_slot_id: str
    observation_revision: str | None
    threshold: Decimal | None
    invalidation: Decimal | None
    reached_threshold: bool | None
    reached_invalidation: bool | None
    status: EntryStatus
    availability: Availability
    opening_price: Decimal | None = None
    reason: str | None = None


class BoundaryKind(str, Enum):
    MARKET_STRUCTURE = "market_structure_reset"
    DATA_QUALITY = "data_quality_reset"
    SESSION = "session_reset"
    AMBIGUITY = "ambiguity_suspension"


@dataclass(frozen=True)
class Boundary(Event):
    kind: BoundaryKind
    reason: str
    effective_at: datetime


@dataclass(frozen=True)
class Ambiguity(Boundary):
    reference_slot_id: str
    high: Decimal
    low: Decimal
    permitted_for_ambiguous_research: bool


@dataclass(frozen=True)
class Diagnostic(Event):
    reason: str
    revision: str | None = None


@dataclass(frozen=True)
class OpeningGap(Event):
    opening_price: Decimal
    previous_high: Decimal
    previous_low: Decimal


@dataclass(frozen=True)
class Detection:
    provenance: Provenance
    policy: Policy
    events: tuple[Event, ...]
    detector_version: str = DETECTOR_VERSION
