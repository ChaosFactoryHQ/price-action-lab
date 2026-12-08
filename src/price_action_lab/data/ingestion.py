"""Local CSV and Parquet provider for the canonical one-minute schema."""

import csv
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import TextIO

from .dataset import Dataset
from .models import Bar, Instrument, Provenance
from .sessions import Calendar

COLUMNS = ("close_time", "available_at", "open", "high", "low", "close", "volume")


def _timestamp(value: str | datetime) -> datetime:
    if isinstance(value, str):
        if value.endswith("Z"):
            value = value[:-1] + "+00:00"
        return datetime.fromisoformat(value)
    return value


def _rows(rows: Iterable[Mapping]) -> tuple[Bar, ...]:
    bars = []
    for index, row in enumerate(rows, start=1):
        try:
            if set(row) != set(COLUMNS) or any(value is None for value in row.values()):
                raise ValueError("Expected all canonical columns with no nulls")
            prices = [row[name] for name in COLUMNS[2:6]]
            volume = row["volume"]
            bars.append(
                Bar(
                    _timestamp(row["close_time"]),
                    _timestamp(row["available_at"]),
                    *(float(price) if isinstance(price, str) else price for price in prices),
                    int(volume) if isinstance(volume, str) else volume,
                )
            )
        except (TypeError, ValueError, OverflowError) as error:
            raise ValueError(f"Invalid data row {index}: {error}") from error
    return tuple(bars)


def read_csv(source: TextIO) -> tuple[Bar, ...]:
    reader = csv.DictReader(source)
    if reader.fieldnames is None or sorted(reader.fieldnames) != sorted(COLUMNS):
        raise ValueError("CSV header must contain exactly the canonical columns")
    return _rows(reader)


@dataclass(frozen=True)
class FileProvider:
    path: Path

    def load(self, instrument: Instrument, calendar: Calendar, provenance: Provenance) -> Dataset:
        suffix = self.path.suffix.lower()
        if suffix == ".csv":
            with self.path.open(encoding="utf-8", newline="") as source:
                bars = read_csv(source)
        elif suffix == ".parquet":
            try:
                import pyarrow.parquet as parquet
            except ImportError as error:
                raise RuntimeError("Install the 'parquet' extra to read Parquet files") from error
            table = parquet.ParquetFile(self.path).read()
            if sorted(table.column_names) != sorted(COLUMNS):
                raise ValueError("Parquet must contain exactly the canonical columns")
            bars = _rows(table.to_pylist())
        else:
            raise ValueError("Historical source must be a local CSV or Parquet file")
        return Dataset(instrument, provenance, calendar, bars)
