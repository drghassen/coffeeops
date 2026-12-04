import json

import pytest

from coffeeops.clients.loki import LokiEvent
from coffeeops.engine.correlation import correlate_events
from coffeeops.engine.triage import assess_incident, classify_severity
from coffeeops.models.event import parse_event

BASE_NS = 1796341843632596800
REQUEST_ID = "ba6f7d96-dee7-43c2-905d-01d639ef6807"


def make_item(timestamp_ns=BASE_NS, **overrides):
    payload = {
        "timestamp": "2026-12-03T23:50:43Z",
        "level": "ERROR",
        "service": "taskflow-backend",
        "environment": "sandbox",
        "request_id": REQUEST_ID,
        "event": "application.failure",
        "error_code": "UNKNOWN_ERROR",
        "message": "Application failure",
        "synthetic": True,
    }

    payload.update(overrides)

    return LokiEvent(
        timestamp_ns=timestamp_ns,
        event=parse_event(json.dumps(payload)),
    )


@pytest.mark.parametrize(
    ("overrides", "expected"),
    [
        ({"level": "FATAL"}, "CRITICAL"),
        ({"error_code": "HTTP_503"}, "HIGH"),
        ({"error_code": "DB_CONNECTION_FAILED"}, "HIGH"),
        ({"http_status": 502}, "HIGH"),
        ({"error_code": "VALIDATION_FAILED"}, "LOW"),
        ({"error_code": "UNKNOWN_ERROR"}, "MEDIUM"),
    ],
)
def test_severity(overrides, expected):
    group = correlate_events([make_item(**overrides)])[0]

    severity, reason = classify_severity(group)

    assert severity == expected
    assert reason


def test_multiservice_severity():
    first = make_item()

    second = make_item(
        timestamp_ns=BASE_NS + 100,
        service="taskflow-frontend",
    )

    group = correlate_events([first, second])[0]

    severity, _ = classify_severity(group)

    assert severity == "HIGH"


def test_critical_unknown_cause():
    item = make_item(level="FATAL")

    group = correlate_events([item])[0]

    assessment = assess_incident(group)

    assert assessment.severity == "CRITICAL"
    assert assessment.diagnostic.confidence == "LOW"
    assert assessment.diagnostic.rule_id == "UNKNOWN"
    assert assessment.runbook.runbook_id == "RB-000"


@pytest.mark.parametrize(
    ("code", "runbook_id"),
    [
        ("DB_CONNECTION_FAILED", "RB-001"),
        ("DB_QUERY_FAILED", "RB-002"),
        ("FRONTEND_RUNTIME_ERROR", "RB-003"),
        ("UNKNOWN_ERROR", "RB-000"),
    ],
)
def test_runbook_selection(code, runbook_id):
    item = make_item(error_code=code)

    group = correlate_events([item])[0]

    assessment = assess_incident(group)

    assert assessment.runbook.runbook_id == runbook_id
    assert assessment.runbook.investigation
    assert assessment.runbook.remediation
    assert assessment.runbook.verification
    assert assessment.group == group


def test_ambiguous_runbook():
    first = make_item(
        error_code="DB_CONNECTION_FAILED",
    )

    second = make_item(
        timestamp_ns=BASE_NS + 100,
        error_code="FRONTEND_RUNTIME_ERROR",
        service="taskflow-frontend",
    )

    group = correlate_events([first, second])[0]

    assessment = assess_incident(group)

    assert assessment.diagnostic.rule_id == "AMBIGUOUS"
    assert assessment.runbook.runbook_id == "RB-004"


def test_synthetic_severity_is_consistent():
    simulated = make_item(
        error_code="HTTP_503",
        synthetic=True,
    )

    real = make_item(
        error_code="HTTP_503",
        synthetic=False,
    )

    simulated_group = correlate_events([simulated])[0]
    real_group = correlate_events([real])[0]

    assert classify_severity(simulated_group) == classify_severity(real_group)
