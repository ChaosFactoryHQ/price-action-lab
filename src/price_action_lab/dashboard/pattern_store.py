"""Versioned local context and review ledgers. Generated detector output is read-only."""

import json
import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from price_action_lab.patterns.counting_models import Qualification

ACTIONS = ("Accept", "Reject", "Correct", "Add missed pattern", "Mark ambiguous", "Add note")
STANDARD_LABELS = tuple(f"{side}{n}" for side in ("H", "L") for n in range(1, 5))


class PatternStore:
    def __init__(self, path: Path):
        self.path = path

    def connect(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        connection = sqlite3.connect(self.path)
        with connection:
            schema = connection.execute("PRAGMA user_version").fetchone()[0]
            if schema == 0:
                connection.executescript("""
                    CREATE TABLE IF NOT EXISTS ledger (
                        seq INTEGER PRIMARY KEY,
                        id TEXT NOT NULL UNIQUE,
                        series TEXT NOT NULL,
                        kind TEXT NOT NULL,
                        payload TEXT NOT NULL
                    );
                    CREATE INDEX IF NOT EXISTS ledger_series ON ledger(series, kind, seq);
                    PRAGMA user_version = 1;
                """)
            elif schema != 1:
                connection.close()
                raise ValueError(f"Unsupported pattern ledger schema {schema}")
        return connection

    def records(self, series: str, kind: str) -> list[dict]:
        if not self.path.exists():
            return []
        with closing(self.connect()) as connection:
            rows = connection.execute(
                "SELECT payload FROM ledger WHERE series = ? AND kind = ? ORDER BY seq",
                (series, kind),
            )
            return [json.loads(row[0]) for row in rows]

    def save_context(
        self,
        series: str,
        *,
        start: str,
        end: str | None,
        qualification: str | None,
        note: str,
        scope: dict,
    ) -> dict:
        if qualification is not None:
            Qualification(qualification)
        if end is not None and end < start:
            raise ValueError("The last candle must be on or after the first candle")
        return self.append(
            series,
            "context",
            dict(
                start=start,
                end=end,
                qualification=qualification,
                note=note,
                scope=scope,
                retrospective=True,
            ),
        )

    def save_review(
        self,
        series: str,
        *,
        scope: dict,
        run_id: str,
        slot: str,
        action: str,
        note: str,
        classification: str | None,
        proposal: dict | None = None,
    ) -> dict:
        if action not in ACTIONS:
            raise ValueError("Unknown review action")
        if not note.strip() and action in (
            "Correct",
            "Reject",
            "Add missed pattern",
            "Mark ambiguous",
            "Add note",
        ):
            raise ValueError("Add a short reason or note for this decision")
        if action in ("Correct", "Add missed pattern") and classification not in STANDARD_LABELS:
            raise ValueError("Choose the proposed H1–H4 or L1–L4 classification")
        if proposal is not None and (
            proposal["slot_id"] != slot
            or proposal["run_id"] != run_id
            or proposal["scope"] != scope
        ):
            raise ValueError("The proposal must match the selected candle, dataset and run")
        if action == "Add missed pattern" and proposal is not None:
            raise ValueError("A missed pattern is a manual annotation without a generated proposal")
        if action in ("Accept", "Reject", "Correct") and proposal is None:
            raise ValueError("Select a generated proposal for this review")
        if action == "Correct" and proposal["kind"] not in ("Attempt", "Ambiguity"):
            raise ValueError("A trigger observation does not have a structural classification")
        return self.append(
            series,
            "review",
            dict(
                scope=scope,
                run_id=run_id,
                slot_id=slot,
                action=action,
                note=note,
                classification=classification,
                proposal=proposal,
                proposal_id=proposal["event_id"] if proposal else None,
            ),
        )

    def append(self, series: str, kind: str, payload: dict) -> dict:
        with closing(self.connect()) as connection, connection:
            connection.execute("BEGIN IMMEDIATE")
            previous = None
            if kind == "review" and payload["proposal_id"]:
                row = connection.execute(
                    """
                    SELECT id FROM ledger
                    WHERE series = ? AND kind = 'review'
                      AND json_extract(payload, '$.proposal_id') = ?
                    ORDER BY seq DESC LIMIT 1
                """,
                    (series, payload["proposal_id"]),
                ).fetchone()
                previous = row[0] if row else None
            record = dict(
                payload,
                schema_version=1,
                id=uuid4().hex,
                series=series,
                recorded_at=datetime.now(timezone.utc).isoformat(),
                supersedes=previous,
            )
            connection.execute(
                "INSERT INTO ledger(id, series, kind, payload) VALUES (?, ?, ?, ?)",
                (record["id"], series, kind, json.dumps(record, sort_keys=True)),
            )
        return record
