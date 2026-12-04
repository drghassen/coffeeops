import json

import pytest

from coffeeops.clients.loki import LokiEvent
from coffeeops.engine.correlation import correlate_events
from coffeeops.engine.triage import assess_incident
from coffeeops.models.event import parse_event
from coffeeops.repositories.incidents import (
    IncidentRepository,
    incident_identity,
)

BASE_NS = 1796341843632596800


def make_item(timestamp_ns=BASE_NS, **overrides):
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

    return LokiEvent(
        timestamp_ns=timestamp_ns,
        event=parse_event(json.dumps(payload)),
    )


def make_assessment(*items):
    group = correlate_events(items)[0]

    return assess_incident(group)


def test_persistence(tmp_path):
    path = tmp_path / "incidents.db"

    repository = IncidentRepository(path)

    assessment = make_assessment(make_item())
    saved = repository.save(assessment)

    reopened = IncidentRepository(path)
    loaded = reopened.get(saved.incident_id)

    assert loaded == saved
    assert loaded.status == "OPEN"
    assert loaded.snapshot["severity"] == "HIGH"
    assert loaded.snapshot["event_count"] == 1


def test_idempotent_insert_preserves_status(tmp_path):
    repository = IncidentRepository(tmp_path / "incidents.db")

    assessment = make_assessment(make_item())

    saved = repository.save(assessment)

    updated = repository.set_status(
        saved.incident_id,
        "ACKNOWLEDGED",
    )

    replayed = repository.save(assessment)

    assert replayed == updated
    assert len(repository.list_incidents()) == 1


def test_incident_lifecycle(tmp_path):
    repository = IncidentRepository(tmp_path / "incidents.db")

    saved = repository.save(make_assessment(make_item()))

    for status in (
        "ACKNOWLEDGED",
        "RESOLVED",
        "OPEN",
    ):
        updated = repository.set_status(
            saved.incident_id,
            status,
        )

        assert updated.status == status

    assert repository.get(saved.incident_id).status == "OPEN"


def test_changed_events_create_distinct_snapshot():
    first = make_item()

    second = make_item(
        timestamp_ns=BASE_NS + 100_000_000,
        error_code="HTTP_503",
    )

    original = make_assessment(first)
    expanded = make_assessment(first, second)

    assert incident_identity(original) != incident_identity(expanded)


def test_identity_is_independent_of_input_order():
    first = make_item()
    second = make_item(error_code="HTTP_503")

    original = make_assessment(first, second)
    reordered = make_assessment(second, first)

    assert incident_identity(original) == incident_identity(reordered)


def test_synthetic_isolation():
    simulated = make_assessment(make_item(synthetic=True))

    real = make_assessment(make_item(synthetic=False))

    assert incident_identity(simulated) != incident_identity(real)


def test_missing_and_invalid_status(tmp_path):
    repository = IncidentRepository(tmp_path / "incidents.db")

    assert repository.get("missing") is None
    assert repository.list_incidents() == ()

    with pytest.raises(KeyError):
        repository.set_status("missing", "OPEN")

    with pytest.raises(ValueError):
        repository.set_status("missing", "INVALID")

    with pytest.raises(ValueError):
        repository.list_incidents(limit=0)


def test_ordering_limit_and_metadata(tmp_path):
    repository = IncidentRepository(tmp_path / "incidents.db")

    first = repository.save(make_assessment(make_item(message="raw-message-marker")))

    second = repository.save(make_assessment(make_item(timestamp_ns=BASE_NS + 100)))

    records = repository.list_incidents(limit=1)

    assert records == (second,)
    assert first.incident_id != second.incident_id

    assert "raw-message-marker" not in json.dumps(first.snapshot)

    assert first.snapshot["first_seen_ns"] == str(BASE_NS)
