import csv
import unittest
from datetime import datetime, timedelta
from decimal import Decimal
from importlib import import_module
from pathlib import Path

FIXTURES = Path(__file__).parent / "fixtures"
COMPONENTS = (
    "data",
    "indicators",
    "patterns",
    "context",
    "strategies",
    "backtesting",
    "risk",
    "analysis",
    "dashboard",
    "research",
    "reporting",
)


class FoundationTests(unittest.TestCase):
    def test_package_components_are_importable(self):
        for component in COMPONENTS:
            with self.subTest(component=component):
                import_module(f"price_action_lab.{component}")

    def test_synthetic_ohlcv_contract(self):
        cases = {
            "1m": [timedelta(minutes=1), timedelta(minutes=1)],
            "daily": [timedelta(days=1), timedelta(days=3)],
        }
        for timeframe, expected_intervals in cases.items():
            with self.subTest(timeframe=timeframe):
                path = FIXTURES / f"synthetic_ohlcv_{timeframe}.csv"
                with path.open(encoding="utf-8", newline="") as fixture:
                    reader = csv.DictReader(fixture)
                    self.assertEqual(
                        reader.fieldnames, ["timestamp", "open", "high", "low", "close", "volume"]
                    )
                    rows = list(reader)
                self.assertEqual(len(rows), len(expected_intervals) + 1)

                timestamps = []
                for row in rows:
                    self.assertTrue(row["timestamp"].endswith("Z"))
                    timestamps.append(datetime.fromisoformat(row["timestamp"][:-1] + "+00:00"))
                    opening, high, low, closing = (
                        Decimal(row[field]) for field in ("open", "high", "low", "close")
                    )
                    self.assertTrue(low <= min(opening, closing) <= max(opening, closing) <= high)
                    self.assertGreaterEqual(int(row["volume"]), 0)

                intervals = [end - start for start, end in zip(timestamps, timestamps[1:])]
                self.assertEqual(intervals, expected_intervals)
