import json

import pytest

from coffeeops.clients.loki import LokiEvent
from coffeeops.engine.correlation import correlate_events
from coffeeops.engine.rca import diagnose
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
        "event": "database.connection_failed",
        "error_code": "DB_CONNECTION_FAILED",
        "message": "Database unavailable",
        "synthetic": True,
    }

    payload.update(overrides)

    return LokiEvent(
        timestamp_ns=timestamp_ns,
        event=parse_event(json.dumps(payload)),
    )


def test_database_failure_chain():
    database = make_item(
        service="taskflow-postgres",
    )

    backend = make_item(
        timestamp_ns=BASE_NS + 100_000_000,
        event="http.request_failed",
        error_code="HTTP_503",
    )

    frontend = make_item(
        timestamp_ns=BASE_NS + 200_000_000,
        service="taskflow-frontend",
        event="api.request_failed",
        error_code="API_REQUEST_FAILED",
    )

    group = correlate_events([frontend, backend, database])[0]

    result = diagnose(group)

    assert result.rule_id == "DB_CONNECTIVITY"
    assert result.suspected_component == "taskflow-postgres"
    assert result.confidence == "HIGH"
    assert result.evidence == (database,)
    assert result.symptoms == (backend, frontend)
    assert result.next_action


def test_standalone_database_failure():
    group = correlate_events([make_item()])[0]

    result = diagnose(group)

    assert result.rule_id == "DB_CONNECTIVITY"
    assert result.confidence == "MEDIUM"
    assert not result.symptoms


def test_dependency_attribution():
    item = make_item(
        service="taskflow-backend",
        dependency="taskflow-postgres",
    )

    result = diagnose(correlate_events([item])[0])

    assert result.suspected_component == "taskflow-postgres"
    assert result.evidence[0].event.service == "taskflow-backend"


@pytest.mark.parametrize(
    ("code", "expected_rule"),
    [
        ("DB_QUERY_FAILED", "DB_QUERY_FAILURE"),
        ("FRONTEND_RUNTIME_ERROR", "FRONTEND_RUNTIME"),
    ],
)
def test_supported_rules(code, expected_rule):
    item = make_item(error_code=code)

    result = diagnose(correlate_events([item])[0])

    assert result.rule_id == expected_rule
    assert result.confidence == "MEDIUM"


@pytest.mark.parametrize(
    "code",
    [
        "HTTP_503",
        "API_REQUEST_FAILED",
        "RESILIENCE_TEST",
        "UNKNOWN_ERROR",
    ],
)
def test_unknown_root_cause(code):
    item = make_item(error_code=code)

    result = diagnose(correlate_events([item])[0])

    assert result.rule_id == "UNKNOWN"
    assert result.confidence == "LOW"
    assert result.suspected_component is None
    assert result.evidence == (item,)


def test_multiple_candidate_causes():
    database = make_item()

    frontend = make_item(
        timestamp_ns=BASE_NS + 100,
        service="taskflow-frontend",
        error_code="FRONTEND_RUNTIME_ERROR",
    )

    group = correlate_events([database, frontend])[0]

    result = diagnose(group)

    assert result.rule_id == "AMBIGUOUS"
    assert result.confidence == "LOW"
    assert result.suspected_component is None
    assert len(result.evidence) == 2


def test_reversed_symptom_order():
    database = make_item(
        timestamp_ns=BASE_NS + 300,
    )

    backend = make_item(
        timestamp_ns=BASE_NS + 100,
        error_code="HTTP_503",
    )

    frontend = make_item(
        timestamp_ns=BASE_NS + 200,
        service="taskflow-frontend",
        error_code="API_REQUEST_FAILED",
    )

    group = correlate_events([database, frontend, backend])[0]

    result = diagnose(group)

    assert result.confidence == "MEDIUM"
    assert not result.symptoms


def test_same_service_is_not_multilayer_evidence():
    database = make_item()

    backend = make_item(
        timestamp_ns=BASE_NS + 100,
        error_code="HTTP_503",
    )

    api_failure = make_item(
        timestamp_ns=BASE_NS + 200,
        error_code="API_REQUEST_FAILED",
    )

    group = correlate_events([database, backend, api_failure])[0]

    result = diagnose(group)

    assert result.confidence == "MEDIUM"
