from dataclasses import dataclass
from typing import Literal

from coffeeops.clients.loki import LokiEvent
from coffeeops.engine.correlation import CorrelationGroup

RCA_VERSION = "v1"

Confidence = Literal["HIGH", "MEDIUM", "LOW"]


@dataclass(frozen=True, slots=True)
class Diagnostic:
    rule_id: str
    title: str
    suspected_component: str | None
    confidence: Confidence
    explanation: str
    evidence: tuple[LokiEvent, ...]
    symptoms: tuple[LokiEvent, ...]
    next_action: str
    engine_version: str = RCA_VERSION


RULES = {
    "DB_CONNECTION_FAILED": (
        "DB_CONNECTIVITY",
        "Database Connectivity Failure",
        "An explicit database connectivity failure was reported.",
        (
            "Check database availability, network connectivity, "
            "authentication and connection pool health."
        ),
    ),
    "DB_QUERY_FAILED": (
        "DB_QUERY_FAILURE",
        "Database Query Failure",
        "An explicit database query failure was reported.",
        "Inspect database error codes, schema compatibility, permissions and recent migrations.",
    ),
    "FRONTEND_RUNTIME_ERROR": (
        "FRONTEND_RUNTIME",
        "Frontend Runtime Failure",
        "An explicit frontend runtime failure was reported.",
        "Inspect the browser console, application stack trace and recent frontend deployments.",
    ),
}


def diagnose(group: CorrelationGroup) -> Diagnostic:
    """Generate an explainable, evidence-based diagnostic."""

    candidates = tuple(item for item in group.events if item.event.error_code in RULES)

    if not candidates:
        return Diagnostic(
            rule_id="UNKNOWN",
            title="Undetermined Root Cause",
            suspected_component=None,
            confidence="LOW",
            explanation=("The available events do not identify a supported root cause."),
            evidence=group.events,
            symptoms=(),
            next_action=(
                "Inspect correlated logs and dependency health. "
                "Collect additional diagnostic evidence."
            ),
        )

    identities = {
        (
            item.event.error_code,
            item.event.dependency or item.event.service,
        )
        for item in candidates
    }

    if len(identities) > 1:
        return Diagnostic(
            rule_id="AMBIGUOUS",
            title="Multiple Candidate Causes",
            suspected_component=None,
            confidence="LOW",
            explanation=(
                "Multiple distinct failure signals were found. "
                "A single root cause cannot be selected safely."
            ),
            evidence=candidates,
            symptoms=(),
            next_action=("Investigate each candidate failure and verify the dependency topology."),
        )

    primary = candidates[0]
    code = primary.event.error_code

    rule_id, title, explanation, next_action = RULES[code]

    component = primary.event.dependency or primary.event.service

    symptoms = tuple(
        item
        for item in group.events
        if item.timestamp_ns > primary.timestamp_ns
        and item.event.error_code
        in {
            "HTTP_500",
            "HTTP_503",
            "API_REQUEST_FAILED",
        }
    )

    confidence: Confidence = "MEDIUM"

    if code == "DB_CONNECTION_FAILED" and group.request_id is not None:
        backend_errors = [item for item in symptoms if item.event.error_code == "HTTP_503"]

        frontend_errors = [
            item for item in symptoms if item.event.error_code == "API_REQUEST_FAILED"
        ]

        ordered_chain = any(
            backend.timestamp_ns < frontend.timestamp_ns
            and backend.event.service != frontend.event.service
            for backend in backend_errors
            for frontend in frontend_errors
        )

        if ordered_chain:
            confidence = "HIGH"

            explanation += (
                " A correlated HTTP 503 and subsequent API failure "
                "match the expected dependency failure pattern."
            )

    return Diagnostic(
        rule_id=rule_id,
        title=title,
        suspected_component=component,
        confidence=confidence,
        explanation=explanation,
        evidence=candidates,
        symptoms=symptoms,
        next_action=next_action,
    )
