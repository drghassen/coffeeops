import json
from datetime import UTC
from uuid import UUID

import pytest
from pydantic import ValidationError

from coffeeops.models.event import parse_event


def valid_payload(**overrides):
    payload = {
        "timestamp": "2026-12-04T00:50:43.732Z",
        "level": "ERROR",
        "service": "taskflow-backend",
        "environment": "sandbox",
        "request_id": "ba6f7d96-dee7-43c2-905d-01d639ef6807",
        "event": "database.connection_failed",
        "error_code": "DB_CONNECTION_FAILED",
        "message": "PostgreSQL connection unavailable",
        "dependency": "taskflow-postgres",
        "http_status": 503,
        "duration_ms": 3000,
        "synthetic": True,
    }

    payload.update(overrides)
    return payload


def test_valid_event():
    event = parse_event(json.dumps(valid_payload()))

    assert event.service == "taskflow-backend"
    assert event.error_code == "DB_CONNECTION_FAILED"
    assert event.http_status == 503
    assert event.duration_ms == 3000
    assert event.synthetic is True
    assert event.is_error is True
    assert isinstance(event.request_id, UUID)


def test_utc_normalization():
    payload = valid_payload(timestamp="2026-12-04T01:50:43.732+01:00")

    event = parse_event(json.dumps(payload))

    assert event.timestamp.tzinfo == UTC
    assert event.timestamp.hour == 0
    assert event.timestamp.minute == 50


def test_independent_event_without_request_id():
    payload = valid_payload(request_id=None)

    event = parse_event(json.dumps(payload))

    assert event.request_id is None


def test_info_event_without_error_code():
    payload = valid_payload(
        level="INFO",
        error_code=None,
    )

    event = parse_event(json.dumps(payload))

    assert event.is_error is False


def test_required_field_missing():
    payload = valid_payload()
    del payload["service"]

    with pytest.raises(ValidationError):
        parse_event(json.dumps(payload))


def test_invalid_json():
    with pytest.raises(ValidationError):
        parse_event("not valid JSON")


@pytest.mark.parametrize(
    "overrides",
    [
        {"level": "UNKNOWN"},
        {"environment": "invalid"},
        {"service": ""},
        {"request_id": "not-a-uuid"},
        {"error_code": None},
        {"http_status": 999},
        {"http_status": "503"},
        {"duration_ms": -1},
        {"synthetic": "true"},
        {"timestamp": "invalid-date"},
        {"timestamp": "2026-12-04T00:50:43"},
        {"message": ""},
        {"message": "   "},
        {"unexpected_field": "unexpected"},
    ],
)
def test_invalid_event(overrides):
    payload = valid_payload(**overrides)

    with pytest.raises(ValidationError):
        parse_event(json.dumps(payload))


def test_nanosecond_timestamp():
    payload = valid_payload(timestamp="2026-12-03T23:50:43.632596800Z")

    event = parse_event(json.dumps(payload))

    assert event.timestamp.microsecond == 632596


@pytest.mark.parametrize(
    "timestamp",
    [
        1796341843,
        "2026-02-30T00:50:43Z",
    ],
)
def test_invalid_timestamp_rejected(timestamp):
    payload = valid_payload(timestamp=timestamp)

    with pytest.raises(ValidationError) as exc:
        parse_event(json.dumps(payload))

    assert any(error["loc"] == ("timestamp",) for error in exc.value.errors(include_input=False))
