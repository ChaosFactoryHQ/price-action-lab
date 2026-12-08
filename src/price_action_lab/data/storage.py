"""Immutable, checksummed local snapshots."""

import hashlib
import json
import os
from dataclasses import asdict
from datetime import date, datetime
from pathlib import Path
from tempfile import NamedTemporaryFile

from .dataset import Dataset
from .models import Bar, Exchange, Instrument, Provenance
from .sessions import Calendar, Segment, Session


def _encode(value) -> bytes:
    def iso(item):
        if isinstance(item, date):
            return item.isoformat()
        raise TypeError(f"Unsupported snapshot value: {type(item).__name__}")

    return json.dumps(value, default=iso, sort_keys=True, allow_nan=False).encode("utf-8")


def _digest(value) -> str:
    return hashlib.sha256(_encode(value)).hexdigest()


class LocalStore:
    """One atomic file per dataset ID and version; versions cannot be overwritten."""

    def __init__(self, root: Path):
        self.root = root

    def _path(self, dataset_id: str, version: str) -> Path:
        return self.root / f"{_digest([dataset_id, version])}.json"

    def save(self, dataset: Dataset) -> Path:
        payload = {
            "schema_version": 1,
            "instrument": asdict(dataset.instrument),
            "provenance": asdict(dataset.provenance),
            "calendar": asdict(dataset.calendar),
            "bars": [asdict(bar) for bar in dataset.bars],
        }
        envelope = _encode({"sha256": _digest(payload), "dataset": payload})
        path = self._path(*dataset.provenance.key)
        self.root.mkdir(parents=True, exist_ok=True)
        with NamedTemporaryFile(dir=self.root, delete=False) as temp:
            temporary = Path(temp.name)
            try:
                temp.write(envelope)
                temp.flush()
                os.fsync(temp.fileno())
                os.link(temporary, path)
            finally:
                temporary.unlink()
        return path

    def files(self) -> tuple[Path, ...]:
        return tuple(sorted(self.root.glob("*.json")))

    def load(self, dataset_id: str, version: str) -> Dataset:
        return self.read(self._path(dataset_id, version))

    def read(self, path: Path) -> Dataset:
        if path.parent.resolve() != self.root.resolve():
            raise ValueError("Snapshot must be in the configured store")
        envelope = json.loads(path.read_bytes())
        payload = envelope["dataset"]
        if payload["schema_version"] != 1 or _digest(payload) != envelope["sha256"]:
            raise ValueError("Snapshot schema or checksum is invalid")
        metadata = payload["provenance"]
        metadata["retrieved_at"] = datetime.fromisoformat(metadata["retrieved_at"])
        provenance = Provenance(**metadata)
        if path.name != self._path(*provenance.key).name:
            raise ValueError("Snapshot path does not match its dataset ID and version")
        instrument_data = payload["instrument"]
        instrument_data["exchange"] = Exchange(**instrument_data["exchange"])
        schedule = payload["calendar"]
        calendar = Calendar(
            Exchange(**schedule["exchange"]),
            schedule["source"],
            schedule["version"],
            date.fromisoformat(schedule["first_date"]),
            date.fromisoformat(schedule["last_date"]),
            tuple(
                Session(
                    date.fromisoformat(session["trading_date"]),
                    tuple(
                        Segment(
                            datetime.fromisoformat(segment["opens"]),
                            datetime.fromisoformat(segment["closes"]),
                        )
                        for segment in session["segments"]
                    ),
                )
                for session in schedule["sessions"]
            ),
        )
        bars = []
        for row in payload["bars"]:
            for field in ("close_time", "available_at"):
                row[field] = datetime.fromisoformat(row[field])
            bars.append(Bar(**row))
        return Dataset(Instrument(**instrument_data), provenance, calendar, tuple(bars))
