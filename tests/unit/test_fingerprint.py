import json

import pytest

from coffeeops.clients.loki import LokiEvent
from coffeeops.engine.fingerprint import fingerprint, group_errors
from coffeeops.models.event import parse_event


def make_event(**overrides):
    payload = {
        "timestamp": "2026-12-03T23:50:43Z",
        "level": "ERROR",
        "service": "taskflow-backend",
        "environment": "sandbox",
        "request_id": "ba6f7d96-dee7-43c2-905d-01d639ef6807",
        "event": "database.connection_failed",
        "error_code": "DB_CONNECTION_FAILED",
        "message": "Database unavailable",
        "synthetic": True,
    }

    payload.update(overrides)

    return parse_event(json.dumps(payload))


def test_fingerprint_is_stable():
    first = make_event()

    second = make_event(
        timestamp="2026-12-03T23:51:00Z",
        request_id="49195e3f-f805-4681-8122-01c6552ca101",
        message="Database connection timeout",
        level="FATAL",
    )

    assert fingerprint(first) == fingerprint(second)
    assert fingerprint(first).startswith("v1:")
    assert len(fingerprint(first)) == 67


@pytest.mark.parametrize(
    "overrides",
    [
        {"service": "taskflow-postgres"},
        {"environment": "production"},
        {"event": "database.query_failed"},
        {"error_code": "DB_QUERY_FAILED"},
        {"synthetic": False},
    ],
)
def test_identity_isolation(overrides):
    first = make_event()
    second = make_event(**overrides)

    assert fingerprint(first) != fingerprint(second)


def test_group_errors():
    first = LokiEvent(
        timestamp_ns=200,
        event=make_event(),
    )

    second = LokiEvent(
        timestamp_ns=100,
        event=make_event(
            message="Database timeout",
            request_id=None,
        ),
    )

    third = LokiEvent(
        timestamp_ns=300,
        event=make_event(
            error_code="DB_QUERY_FAILED",
        ),
    )

    groups = group_errors([first, third, second])

    assert len(groups) == 2

    group = groups[fingerprint(first.event)]

    assert len(group) == 2
    assert group[0].timestamp_ns == 100
    assert group[1].timestamp_ns == 200

    assert sum(len(items) for items in groups.values()) == 3


def test_empty_input():
    assert group_errors([]) == {}


def test_non_error_rejected():
    event = make_event(
        level="INFO",
        error_code=None,
    )

    with pytest.raises(ValueError):
        fingerprint(event)
