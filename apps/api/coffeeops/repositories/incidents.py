import hashlib
import json
import sqlite3
import time
from contextlib import closing
from dataclasses import asdict, dataclass
from pathlib import Path

from coffeeops.clients.loki import LokiEvent
from coffeeops.engine.triage import IncidentAssessment

SCHEMA_VERSION = 1

VALID_STATUSES = frozenset(
    {
        "OPEN",
        "ACKNOWLEDGED",
        "RESOLVED",
    }
)


@dataclass(frozen=True, slots=True)
class IncidentRecord:
    incident_id: str
    status: str
    snapshot: dict[str, object]
    created_at_ns: int
    updated_at_ns: int


def canonical_json(value: object) -> str:
    return json.dumps(
        value,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=True,
        allow_nan=False,
    )


def digest(value: object) -> str:
    return hashlib.sha256(canonical_json(value).encode("utf-8")).hexdigest()


def event_identity(item: LokiEvent) -> str:
    return digest(
        {
            "timestamp_ns": str(item.timestamp_ns),
            "event": item.event.model_dump(mode="json"),
        }
    )


def incident_identity(assessment: IncidentAssessment) -> str:
    identities = sorted(event_identity(item) for item in assessment.group.events)

    return "inc-v1-" + digest(identities)


def event_metadata(item: LokiEvent) -> dict[str, object]:
    event = item.event

    return {
        "event_id": event_identity(item),
        "timestamp_ns": str(item.timestamp_ns),
        "timestamp": event.timestamp.isoformat(),
        "service": event.service,
        "level": event.level,
        "event": event.event,
        "error_code": event.error_code,
        "dependency": event.dependency,
        "http_status": event.http_status,
    }


def build_snapshot(
    assessment: IncidentAssessment,
) -> dict[str, object]:
    group = assessment.group
    diagnostic = assessment.diagnostic

    return {
        "schema_version": SCHEMA_VERSION,
        "request_id": (str(group.request_id) if group.request_id is not None else None),
        "environment": group.environment,
        "synthetic": group.synthetic,
        "services": group.services,
        "fingerprints": group.fingerprints,
        "event_count": group.event_count,
        "first_seen_ns": str(group.first_seen_ns),
        "last_seen_ns": str(group.last_seen_ns),
        "duration_ms": group.duration_ms,
        "severity": assessment.severity,
        "severity_reason": assessment.severity_reason,
        "diagnostic": {
            "rule_id": diagnostic.rule_id,
            "title": diagnostic.title,
            "suspected_component": diagnostic.suspected_component,
            "confidence": diagnostic.confidence,
            "explanation": diagnostic.explanation,
            "next_action": diagnostic.next_action,
            "engine_version": diagnostic.engine_version,
            "evidence_ids": [event_identity(item) for item in diagnostic.evidence],
            "symptom_ids": [event_identity(item) for item in diagnostic.symptoms],
        },
        "runbook": asdict(assessment.runbook),
        "events": [event_metadata(item) for item in group.events],
    }


class IncidentRepository:
    """Transactional SQLite incident repository."""

    def __init__(self, database_path: Path):
        self.database_path = Path(database_path)
        self.database_path.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

        self.initialize()

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(
            self.database_path,
            timeout=5.0,
        )

        connection.row_factory = sqlite3.Row

        return connection

    def initialize(self) -> None:
        with closing(self._connect()) as conn, conn:
            version = conn.execute("PRAGMA user_version").fetchone()[0]

            if version not in (0, SCHEMA_VERSION):
                raise RuntimeError("Unsupported database schema version")

            conn.execute("""
                CREATE TABLE IF NOT EXISTS incidents (
                    incident_id TEXT PRIMARY KEY,
                    status TEXT NOT NULL CHECK (
                        status IN (
                            'OPEN',
                            'ACKNOWLEDGED',
                            'RESOLVED'
                        )
                    ),
                    first_seen_ns INTEGER NOT NULL,
                    created_at_ns INTEGER NOT NULL,
                    updated_at_ns INTEGER NOT NULL,
                    snapshot_json TEXT NOT NULL
                )
            """)

            conn.execute("""
                CREATE INDEX IF NOT EXISTS
                idx_incidents_first_seen
                ON incidents(first_seen_ns DESC)
            """)

            conn.execute("PRAGMA user_version = 1")

    @staticmethod
    def _record(row: sqlite3.Row) -> IncidentRecord:
        return IncidentRecord(
            incident_id=row["incident_id"],
            status=row["status"],
            snapshot=json.loads(row["snapshot_json"]),
            created_at_ns=row["created_at_ns"],
            updated_at_ns=row["updated_at_ns"],
        )

    def save(
        self,
        assessment: IncidentAssessment,
    ) -> IncidentRecord:
        incident_id = incident_identity(assessment)
        snapshot = canonical_json(build_snapshot(assessment))
        now = time.time_ns()

        with closing(self._connect()) as conn, conn:
            conn.execute(
                """
                INSERT INTO incidents (
                    incident_id,
                    status,
                    first_seen_ns,
                    created_at_ns,
                    updated_at_ns,
                    snapshot_json
                )
                VALUES (?, 'OPEN', ?, ?, ?, ?)
                ON CONFLICT(incident_id) DO NOTHING
                """,
                (
                    incident_id,
                    assessment.group.first_seen_ns,
                    now,
                    now,
                    snapshot,
                ),
            )

            row = conn.execute(
                "SELECT * FROM incidents WHERE incident_id = ?",
                (incident_id,),
            ).fetchone()

            if row is None:
                raise RuntimeError("Incident persistence failed")

            return self._record(row)

    def get(
        self,
        incident_id: str,
    ) -> IncidentRecord | None:
        with closing(self._connect()) as conn:
            row = conn.execute(
                "SELECT * FROM incidents WHERE incident_id = ?",
                (incident_id,),
            ).fetchone()

        return self._record(row) if row is not None else None

    def list_incidents(
        self,
        limit: int = 100,
    ) -> tuple[IncidentRecord, ...]:
        if not 1 <= limit <= 1000:
            raise ValueError("Invalid incident query limit")

        with closing(self._connect()) as conn:
            rows = conn.execute(
                """
                SELECT * FROM incidents
                ORDER BY first_seen_ns DESC, incident_id
                LIMIT ?
                """,
                (limit,),
            ).fetchall()

        return tuple(self._record(row) for row in rows)

    def summarize(
        self,
        environment: str | None = None,
        synthetic: bool | None = None,
    ) -> dict[str, int]:
        """Aggregate persisted incident snapshots."""

        with closing(self._connect()) as conn:
            row = conn.execute(
                """
                WITH filtered AS (
                    SELECT status, snapshot_json
                    FROM incidents
                    WHERE (
                        ? IS NULL
                        OR json_extract(
                            snapshot_json, '$.environment'
                        ) = ?
                    )
                    AND (
                        ? IS NULL
                        OR json_extract(
                            snapshot_json, '$.synthetic'
                        ) = ?
                    )
                )
                SELECT
                    COUNT(*) AS total_incidents,

                    COUNT(CASE WHEN status = 'OPEN'
                        THEN 1 END) AS open_incidents,

                    COUNT(CASE WHEN status = 'ACKNOWLEDGED'
                        THEN 1 END) AS acknowledged_incidents,

                    COUNT(CASE WHEN status = 'RESOLVED'
                        THEN 1 END) AS resolved_incidents,

                    COUNT(CASE WHEN json_extract(
                        snapshot_json, '$.severity'
                    ) = 'CRITICAL'
                        THEN 1 END) AS critical_incidents,

                    COUNT(CASE WHEN json_extract(
                        snapshot_json, '$.severity'
                    ) = 'HIGH'
                        THEN 1 END) AS high_incidents,

                    COUNT(CASE WHEN json_extract(
                        snapshot_json, '$.severity'
                    ) = 'MEDIUM'
                        THEN 1 END) AS medium_incidents,

                    COUNT(CASE WHEN json_extract(
                        snapshot_json, '$.severity'
                    ) = 'LOW'
                        THEN 1 END) AS low_incidents,

                    COUNT(CASE WHEN json_array_length(
                        snapshot_json, '$.services'
                    ) > 1
                        THEN 1 END) AS multiservice_incidents,

                    (
                        SELECT COUNT(DISTINCT json_extract(
                            e.value, '$.event_id'
                        ))
                        FROM filtered AS f,
                        json_each(f.snapshot_json, '$.events') AS e
                    ) AS unique_events,

                    (
                        SELECT COUNT(DISTINCT s.value)
                        FROM filtered AS f,
                        json_each(f.snapshot_json, '$.services') AS s
                    ) AS affected_services

                FROM filtered
                """,
                (
                    environment,
                    environment,
                    synthetic,
                    synthetic,
                ),
            ).fetchone()

        return dict(row)

    def set_status(
        self,
        incident_id: str,
        status: str,
    ) -> IncidentRecord:
        if status not in VALID_STATUSES:
            raise ValueError("Invalid incident status")

        with closing(self._connect()) as conn, conn:
            conn.execute(
                """
                UPDATE incidents
                SET status = ?, updated_at_ns = ?
                WHERE incident_id = ? AND status <> ?
                """,
                (
                    status,
                    time.time_ns(),
                    incident_id,
                    status,
                ),
            )

            row = conn.execute(
                "SELECT * FROM incidents WHERE incident_id = ?",
                (incident_id,),
            ).fetchone()

            if row is None:
                raise KeyError("Incident not found")

            return self._record(row)
