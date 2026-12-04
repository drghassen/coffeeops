import json

import pytest

from coffeeops.clients.loki import LokiEvent
from coffeeops.engine.correlation import (
    MAX_CORRELATION_WINDOW_NS,
    correlate_events,
)
from coffeeops.models.event import parse_event

REQUEST_A = "ba6f7d96-dee7-43c2-905d-01d639ef6807"
REQUEST_B = "49195e3f-f805-4681-8122-01c6552ca101"

BASE_NS = 1796341843632596800


def make_item(timestamp_ns=BASE_NS, **overrides):
    payload = {
        "timestamp": "2026-12-03T23:50:43Z",
        "level": "ERROR",
        "service": "taskflow-backend",
        "environment": "sandbox",
        "request_id": REQUEST_A,
        "event": "http.request_failed",
        "error_code": "HTTP_503",
        "message": "Service unavailable",
        "synthetic": True,
    }

    payload.update(overrides)

    return LokiEvent(
        timestamp_ns=timestamp_ns,
        event=parse_event(json.dumps(payload)),
    )


def test_multiservice_correlation():
    database = make_item(
        service="taskflow-postgres",
        event="database.connection_failed",
        error_code="DB_CONNECTION_FAILED",
    )

    backend = make_item(
        timestamp_ns=BASE_NS + 100_000_000,
    )

    frontend = make_item(
        timestamp_ns=BASE_NS + 200_000_000,
        service="taskflow-frontend",
        event="api.request_failed",
        error_code="API_REQUEST_FAILED",
    )

    groups = correlate_events([frontend, database, backend])

    assert len(groups) == 1

    group = groups[0]

    assert group.event_count == 3
    assert group.is_multiservice is True
    assert len(group.services) == 3
    assert len(group.fingerprints) == 3

    assert str(group.request_id) == REQUEST_A
    assert group.environment == "sandbox"
    assert group.synthetic is True

    assert group.first_seen_ns == BASE_NS
    assert group.last_seen_ns == BASE_NS + 200_000_000
    assert group.duration_ms == 200

    assert group.events == (database, backend, frontend)


def test_different_request_ids():
    first = make_item()

    second = make_item(
        timestamp_ns=BASE_NS + 100,
        request_id=REQUEST_B,
    )

    groups = correlate_events([second, first])

    assert len(groups) == 2
    assert groups[0].event_count == 1
    assert groups[0].is_multiservice is False


@pytest.mark.parametrize(
    "overrides",
    [
        {"environment": "production"},
        {"synthetic": False},
    ],
)
def test_context_isolation(overrides):
    first = make_item()

    second = make_item(
        timestamp_ns=BASE_NS + 100,
        **overrides,
    )

    assert len(correlate_events([first, second])) == 2


def test_missing_request_id():
    first = make_item(request_id=None)

    second = make_item(
        timestamp_ns=BASE_NS + 100,
        request_id=None,
    )

    groups = correlate_events([first, second])

    assert len(groups) == 2
    assert all(group.request_id is None for group in groups)
    assert all(group.event_count == 1 for group in groups)


def test_correlation_window():
    first = make_item()

    second = make_item(
        timestamp_ns=BASE_NS + 240_000_000_000,
    )

    third = make_item(
        timestamp_ns=BASE_NS + 480_000_000_000,
    )

    groups = correlate_events([third, first, second])

    assert len(groups) == 2
    assert groups[0].event_count == 2
    assert groups[1].event_count == 1


def test_exact_window_boundary():
    first = make_item()

    second = make_item(
        timestamp_ns=BASE_NS + MAX_CORRELATION_WINDOW_NS,
    )

    groups = correlate_events([first, second])

    assert len(groups) == 1
    assert groups[0].event_count == 2


def test_empty_input():
    assert correlate_events([]) == ()


def test_non_error_rejected():
    item = make_item(
        level="INFO",
        error_code=None,
    )

    with pytest.raises(ValueError):
        correlate_events([item])
