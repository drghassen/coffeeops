import json
from functools import partial

import httpx
import pytest
from fastapi.testclient import TestClient

from coffeeops.config import Settings
from coffeeops.main import create_app

START = 1796341843000000000

WINDOW = {
    "start_ns": str(START),
    "end_ns": str(START + 10_000_000_000),
}

BASE_URL = "/api/v1/incidents"


def make_app(tmp_path, status=200):
    settings = Settings(
        db_path=tmp_path / "incidents.db",
        loki_url="http://loki:3100",
    )

    event = {
        "timestamp": "2026-12-03T23:50:43.632Z",
        "level": "ERROR",
        "service": "taskflow-backend",
        "environment": "sandbox",
        "request_id": "ba6f7d96-dee7-43c2-905d-01d639ef6807",
        "event": "database.connection_failed",
        "error_code": "DB_CONNECTION_FAILED",
        "message": "Database unavailable",
        "dependency": "taskflow-postgres",
        "synthetic": True,
    }

    payload = {
        "status": "success",
        "data": {
            "resultType": "streams",
            "result": [
                {
                    "stream": {
                        "job": "coffeeops",
                        "service_name": "taskflow-backend",
                        "environment": "sandbox",
                        "level": "ERROR",
                    },
                    "values": [
                        [
                            str(START + 632_000_000),
                            json.dumps(event),
                        ]
                    ],
                }
            ],
        },
    }

    def handler(request):
        assert request.url.path == "/loki/api/v1/query_range"

        return httpx.Response(status, json=payload)

    return create_app(
        settings=settings,
        loki_transport=httpx.MockTransport(handler),
    )


def test_incident_lifecycle(tmp_path):
    with operator_client(make_app(tmp_path)) as client:
        initial = client.get(BASE_URL)

        assert initial.status_code == 200
        assert initial.json() == []

        response = client.post(
            f"{BASE_URL}/refresh",
            json=WINDOW,
        )

        assert response.status_code == 200

        result = response.json()

        assert result["received_events"] == 1
        assert result["incident_count"] == 1

        incident = result["incidents"][0]

        incident_id = incident["incident_id"]

        assert incident["status"] == "OPEN"
        assert incident["snapshot"]["severity"] == "HIGH"
        assert incident["snapshot"]["synthetic"] is True
        assert isinstance(incident["created_at_ns"], str)

        detail = client.get(f"{BASE_URL}/{incident_id}")

        assert detail.status_code == 200
        assert detail.json() == incident

        updated = client.patch(
            f"{BASE_URL}/{incident_id}/status",
            json={"status": "ACKNOWLEDGED"},
        )

        assert updated.status_code == 200
        assert updated.json()["status"] == "ACKNOWLEDGED"

        replay = client.post(
            f"{BASE_URL}/refresh",
            json=WINDOW,
        )

        assert replay.status_code == 200
        assert replay.json()["incidents"][0] == updated.json()

        records = client.get(BASE_URL).json()

        assert len(records) == 1


def test_missing_incident(tmp_path):
    incident_id = "inc-v1-" + "a" * 64

    with operator_client(make_app(tmp_path)) as client:
        response = client.get(f"{BASE_URL}/{incident_id}")

        assert response.status_code == 404

        response = client.patch(
            f"{BASE_URL}/{incident_id}/status",
            json={"status": "OPEN"},
        )

        assert response.status_code == 404


@pytest.mark.parametrize(
    "payload",
    [
        {"start_ns": "invalid"},
        {"end_ns": "1"},
        {"limit": 0},
        {"limit": 1001},
        {"start_ns": 1796341843000000000},
        {"unexpected": True},
    ],
)
def test_invalid_refresh(tmp_path, payload):
    body = {**WINDOW, **payload}

    with operator_client(make_app(tmp_path)) as client:
        response = client.post(
            f"{BASE_URL}/refresh",
            json=body,
        )

    assert response.status_code == 422


def test_invalid_status_and_limit(tmp_path):
    incident_id = "inc-v1-" + "a" * 64

    with operator_client(make_app(tmp_path)) as client:
        response = client.patch(
            f"{BASE_URL}/{incident_id}/status",
            json={"status": "INVALID"},
        )

        assert response.status_code == 422

        response = client.get(
            BASE_URL,
            params={"limit": 101},
        )

        assert response.status_code == 422


def test_loki_failure(tmp_path):
    with operator_client(make_app(tmp_path, status=503)) as client:
        response = client.post(
            f"{BASE_URL}/refresh",
            json=WINDOW,
        )

        assert response.status_code == 503
        assert client.get(BASE_URL).json() == []


def test_incomplete_batch(tmp_path):
    with operator_client(make_app(tmp_path)) as client:
        response = client.post(
            f"{BASE_URL}/refresh",
            json={**WINDOW, "limit": 1},
        )

        assert response.status_code == 409
        assert client.get(BASE_URL).json() == []


def test_openapi_incident_routes(tmp_path):
    with operator_client(make_app(tmp_path)) as client:
        paths = client.get("/openapi.json").json()["paths"]

    assert BASE_URL in paths
    assert f"{BASE_URL}/refresh" in paths
    assert f"{BASE_URL}/{{incident_id}}" in paths
    assert f"{BASE_URL}/{{incident_id}}/status" in paths


operator_client = partial(
    TestClient,
    headers={"Authorization": "Bearer " + "a" * 64},
)
