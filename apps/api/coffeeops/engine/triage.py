from dataclasses import dataclass
from typing import Literal

from coffeeops.engine.correlation import CorrelationGroup
from coffeeops.engine.rca import Diagnostic, diagnose

Severity = Literal["CRITICAL", "HIGH", "MEDIUM", "LOW"]

TRIAGE_VERSION = "v1"


@dataclass(frozen=True, slots=True)
class Runbook:
    runbook_id: str
    title: str
    investigation: tuple[str, ...]
    remediation: tuple[str, ...]
    verification: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class IncidentAssessment:
    group: CorrelationGroup
    diagnostic: Diagnostic
    severity: Severity
    severity_reason: str
    runbook: Runbook
    engine_version: str = TRIAGE_VERSION


RUNBOOKS = {
    "DB_CONNECTIVITY": Runbook(
        runbook_id="RB-001",
        title="Database Connectivity Investigation",
        investigation=(
            "Check database service availability.",
            "Verify DNS resolution and network connectivity.",
            "Check database authentication and connection pool health.",
            "Inspect database and backend logs.",
        ),
        remediation=(
            "Correct the verified connectivity or configuration issue.",
            "Restore database connectivity using approved procedures.",
        ),
        verification=(
            "Verify database connectivity from the backend.",
            "Run a known valid application request.",
            "Monitor new database connectivity errors.",
        ),
    ),
    "DB_QUERY_FAILURE": Runbook(
        runbook_id="RB-002",
        title="Database Query Investigation",
        investigation=(
            "Inspect the database error code.",
            "Review schema compatibility and recent migrations.",
            "Check database permissions.",
        ),
        remediation=(
            "Correct the verified query or schema issue.",
            "Review and test changes before deployment.",
        ),
        verification=(
            "Repeat the affected query safely.",
            "Verify the affected application endpoint.",
            "Monitor new database query errors.",
        ),
    ),
    "FRONTEND_RUNTIME": Runbook(
        runbook_id="RB-003",
        title="Frontend Runtime Investigation",
        investigation=(
            "Inspect browser console errors.",
            "Review the application stack trace.",
            "Check recent frontend deployments.",
        ),
        remediation=(
            "Correct the verified frontend defect.",
            "Test the affected user interaction before deployment.",
        ),
        verification=(
            "Repeat the affected browser interaction.",
            "Verify that no new runtime errors are generated.",
        ),
    ),
    "MQTT_CONNECTIVITY": Runbook(
        runbook_id="RB-005",
        title="MQTT Connectivity Investigation",
        investigation=(
            "Check Mosquitto broker availability.",
            "Verify DNS resolution and TCP connectivity to the broker.",
            "Inspect MQTT connection and subscription status.",
            "Review broker and application logs.",
        ),
        remediation=(
            "Restore broker availability using approved procedures.",
            "Correct the verified network or client configuration issue.",
            "Confirm that MQTT clients reconnect successfully.",
        ),
        verification=(
            "Verify MQTT connectivity through the application health endpoint.",
            "Submit a valid scenario command.",
            "Confirm that fresh telemetry reaches the application.",
        ),
    ),
    "TELEMETRY_VALIDATION": Runbook(
        runbook_id="RB-006",
        title="IoT Telemetry Validation Investigation",
        investigation=(
            "Inspect the simulator telemetry schema.",
            "Check required fields, data types and accepted ranges.",
            "Verify compatibility between producer and consumer.",
        ),
        remediation=(
            "Correct the verified telemetry producer or schema mismatch.",
            "Keep invalid telemetry rejected.",
            "Test schema compatibility before deployment.",
        ),
        verification=(
            "Submit valid telemetry and verify acceptance.",
            "Confirm invalid telemetry remains rejected.",
            "Verify that normal telemetry processing continues.",
        ),
    ),
    "AMBIGUOUS": Runbook(
        runbook_id="RB-004",
        title="Multiple Candidate Causes Investigation",
        investigation=(
            "Review each candidate failure independently.",
            "Verify the dependency topology.",
            "Compare timestamps and request correlation evidence.",
        ),
        remediation=(
            "Do not apply speculative fixes.",
            "Address confirmed failures individually.",
        ),
        verification=(
            "Repeat affected application requests.",
            "Verify recovery of each affected component.",
        ),
    ),
    "UNKNOWN": Runbook(
        runbook_id="RB-000",
        title="General Incident Investigation",
        investigation=(
            "Inspect the correlated application logs.",
            "Check affected component and dependency health.",
            "Collect additional diagnostic evidence.",
        ),
        remediation=(
            "Identify the failure before applying changes.",
            "Apply an approved corrective action.",
        ),
        verification=(
            "Repeat the affected application request.",
            "Monitor the system for recurring errors.",
        ),
    ),
}


def classify_severity(
    group: CorrelationGroup,
) -> tuple[Severity, str]:
    """Classify observed technical severity."""

    if any(item.event.level == "FATAL" for item in group.events):
        return "CRITICAL", "At least one FATAL event was observed."

    if group.is_multiservice:
        return "HIGH", "Errors were correlated across multiple services."

    if any(
        item.event.error_code
        in {
            "DB_CONNECTION_FAILED",
            "MQTT_DISCONNECTED",
            "MQTT_CONNECTION_FAILED",
            "MQTT_PUBLISH_FAILED",
            "MQTT_SUBSCRIPTION_FAILED",
            "HTTP_500",
            "HTTP_503",
        }
        or (item.event.http_status is not None and item.event.http_status >= 500)
        for item in group.events
    ):
        return "HIGH", "A dependency or server-side failure was observed."

    if all(item.event.error_code == "VALIDATION_FAILED" for item in group.events):
        return "LOW", "Only validation failures were observed."

    return "MEDIUM", "An application error requires investigation."


def assess_incident(
    group: CorrelationGroup,
) -> IncidentAssessment:
    """Combine RCA, technical severity and operational guidance."""

    diagnostic = diagnose(group)

    severity, reason = classify_severity(group)

    runbook = RUNBOOKS.get(
        diagnostic.rule_id,
        RUNBOOKS["UNKNOWN"],
    )

    return IncidentAssessment(
        group=group,
        diagnostic=diagnostic,
        severity=severity,
        severity_reason=reason,
        runbook=runbook,
    )
