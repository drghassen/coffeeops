from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from coffeeops.clients.loki import MAX_LIMIT, MAX_RANGE_NS
from coffeeops.engine.rca import Confidence
from coffeeops.engine.triage import Severity
from coffeeops.repositories.incidents import IncidentRecord

IncidentStatus = Literal["OPEN", "ACKNOWLEDGED", "RESOLVED"]

NanosecondTimestamp = Annotated[
    str,
    Field(pattern=r"^[0-9]{1,19}$"),
]

MAX_SQLITE_INTEGER = 2**63 - 1


class RefreshRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    start_ns: NanosecondTimestamp
    end_ns: NanosecondTimestamp

    limit: int = Field(
        default=MAX_LIMIT,
        ge=1,
        le=MAX_LIMIT,
    )

    @model_validator(mode="after")
    def validate_range(self):
        start = int(self.start_ns)
        end = int(self.end_ns)

        if end <= start or end > MAX_SQLITE_INTEGER:
            raise ValueError("Invalid time range")

        if end - start > MAX_RANGE_NS:
            raise ValueError("Time range exceeds seven days")

        return self


class StatusRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: IncidentStatus


class EventView(BaseModel):
    event_id: str
    timestamp_ns: NanosecondTimestamp
    timestamp: str
    service: str
    level: str
    event: str
    error_code: str
    dependency: str | None
    http_status: int | None


class DiagnosticView(BaseModel):
    rule_id: str
    title: str
    suspected_component: str | None
    confidence: Confidence
    explanation: str
    next_action: str
    engine_version: str
    evidence_ids: list[str]
    symptom_ids: list[str]


class RunbookView(BaseModel):
    runbook_id: str
    title: str
    investigation: list[str]
    remediation: list[str]
    verification: list[str]


class IncidentSnapshot(BaseModel):
    schema_version: Literal[1]
    request_id: str | None
    environment: str
    synthetic: bool
    services: list[str]
    fingerprints: list[str]
    event_count: int
    first_seen_ns: NanosecondTimestamp
    last_seen_ns: NanosecondTimestamp
    duration_ms: float
    severity: Severity
    severity_reason: str
    diagnostic: DiagnosticView
    runbook: RunbookView
    events: list[EventView]


class IncidentView(BaseModel):
    incident_id: str
    status: IncidentStatus
    snapshot: IncidentSnapshot
    created_at_ns: NanosecondTimestamp
    updated_at_ns: NanosecondTimestamp

    @classmethod
    def from_record(cls, record: IncidentRecord):
        return cls.model_validate(
            {
                "incident_id": record.incident_id,
                "status": record.status,
                "snapshot": record.snapshot,
                "created_at_ns": str(record.created_at_ns),
                "updated_at_ns": str(record.updated_at_ns),
            }
        )


class RefreshResponse(BaseModel):
    received_events: int
    incident_count: int
    incidents: list[IncidentView]


class SummaryView(BaseModel):
    scope: Literal["real", "synthetic", "all"]
    environment: str | None
    total_incidents: int
    unique_events: int
    affected_services: int
    multiservice_incidents: int
    open_incidents: int
    acknowledged_incidents: int
    resolved_incidents: int
    critical_incidents: int
    high_incidents: int
    medium_incidents: int
    low_incidents: int
