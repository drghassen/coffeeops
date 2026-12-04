import json
import sqlite3
from functools import partial

import pytest
from fastapi.testclient import TestClient

from coffeeops.clients.loki import LokiEvent
from coffeeops.config import Settings
from coffeeops.engine.correlation import correlate_events
from coffeeops.engine.triage import assess_incident
from coffeeops.main import create_app
from coffeeops.models.event import parse_event
from coffeeops.repositories.incidents import IncidentRepository

URL = "/api/v1/summary"
BASE_NS = 1796341843632596800


@pytest.fixture
def app(tmp_path):
    return create_app(
        settings=Settings(
            db_path=tmp_path / "incidents.db",
            loki_url="http://127.0.0.1:3100",
        ),
    )


def make_item(timestamp_ns=BASE_NS, **overrides):
    payload = {
        "timestamp": "2026-12-03T23:50:43Z",
        "level": "ERROR",
        "service": "taskflow-backend",
        "environment": "sandbox",
        "request_id": "ba6f7d96-dee7-43c2-905d-01d639ef6807",
        "event": "application.failure",
        "error_code": "HTTP_503",
        "message": "Application unavailable",
        "synthetic": True,
    }

    payload.update(overrides)

    return LokiEvent(
        timestamp_ns=timestamp_ns,
        event=parse_event(json.dumps(payload)),
    )


def persist(repository, *items):
    group = correlate_events(items)[0]

    return repository.save(assess_incident(group))


def test_empty_summary(app):
    with operator_client(app) as client:
        response = client.get(URL)

        assert response.status_code == 200

        result = response.json()

        assert result["scope"] == "real"
        assert result["total_incidents"] == 0
        assert result["unique_events"] == 0
        assert result["affected_services"] == 0

        assert URL in client.get("/openapi.json").json()["paths"]


def test_summary_filters(app):
    with operator_client(app) as client:
        repository = app.state.repository

        synthetic = persist(repository, make_item())

        repository.set_status(
            synthetic.incident_id,
            "ACKNOWLEDGED",
        )

        persist(
            repository,
            make_item(
                environment="production",
                synthetic=False,
                error_code="UNKNOWN_ERROR",
            ),
        )

        all_items = client.get(
            URL,
            params={"scope": "all"},
        ).json()

        real_items = client.get(URL).json()

        synthetic_items = client.get(
            URL,
            params={"scope": "synthetic"},
        ).json()

        filtered = client.get(
            URL,
            params={
                "scope": "all",
                "environment": "production",
            },
        ).json()

    assert all_items["total_incidents"] == 2
    assert all_items["unique_events"] == 2
    assert all_items["affected_services"] == 1
    assert all_items["open_incidents"] == 1
    assert all_items["acknowledged_incidents"] == 1

    assert real_items["total_incidents"] == 1
    assert real_items["medium_incidents"] == 1

    assert synthetic_items["total_incidents"] == 1
    assert synthetic_items["high_incidents"] == 1

    assert filtered["total_incidents"] == 1


def test_overlapping_snapshots(app):
    with operator_client(app) as client:
        repository = app.state.repository

        first = make_item()

        second = make_item(
            timestamp_ns=BASE_NS + 100_000_000,
            service="taskflow-frontend",
            error_code="API_REQUEST_FAILED",
        )

        persist(repository, first)
        persist(repository, first, second)

        response = client.get(
            URL,
            params={"scope": "synthetic"},
        )

    assert response.status_code == 200

    result = response.json()

    assert result["total_incidents"] == 2
    assert result["unique_events"] == 2
    assert result["affected_services"] == 2
    assert result["multiservice_incidents"] == 1
    assert result["high_incidents"] == 2


@pytest.mark.parametrize(
    "params",
    [
        {"scope": "invalid"},
        {"environment": "invalid"},
    ],
)
def test_invalid_filters(app, params):
    with operator_client(app) as client:
        response = client.get(URL, params=params)

    assert response.status_code == 422


def test_storage_failure(app, monkeypatch):
    def fail(*args, **kwargs):
        raise sqlite3.OperationalError("private internal error")

    monkeypatch.setattr(
        IncidentRepository,
        "summarize",
        fail,
    )

    with operator_client(app) as client:
        response = client.get(URL)

    assert response.status_code == 503
    assert "private internal error" not in response.text


operator_client = partial(
    TestClient,
    headers={"Authorization": "Bearer " + "a" * 64},
)
