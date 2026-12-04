import json

import httpx
import pytest
from fastapi.testclient import TestClient

from coffeeops.config import Settings
from coffeeops.main import create_app

URL = "/api/v1/logs/search"

AUTH = {
    "Authorization": "Bearer " + "a" * 64,
}

START = 1796341843000000000

WINDOW = {
    "start_ns": str(START),
    "end_ns": str(START + 10_000_000_000),
}


def make_app(tmp_path, status=200, invalid=False):
    streams = []

    for index, synthetic in enumerate((True, False)):
        service = "taskflow-backend" if synthetic else "national-backend"

        event = {
            "timestamp": "2026-12-03T23:50:43Z",
            "level": "ERROR",
            "service": service,
            "environment": "sandbox",
            "event": "database.connection_failed",
            "error_code": "DB_CONNECTION_FAILED",
            "message": "Database connection unavailable",
            "synthetic": synthetic,
        }

        streams.append(
            {
                "stream": {
                    "job": "coffeeops",
                    "service_name": service,
                    "environment": "sandbox",
                    "level": "ERROR",
                },
                "values": [
                    [
                        str(START + index + 100),
                        json.dumps(event),
                    ]
                ],
            }
        )

    if invalid:
        streams[0]["values"].append(
            [
                str(START + 300),
                "invalid JSON",
            ]
        )

    def handler(request):
        limit = int(request.url.params["limit"])

        payload = {
            "status": "success",
            "data": {
                "resultType": "streams",
                "result": streams[:limit],
            },
        }

        return httpx.Response(status, json=payload)

    return create_app(
        settings=Settings(
            db_path=tmp_path / "incidents.db",
            loki_url="http://loki:3100",
        ),
        loki_transport=httpx.MockTransport(handler),
    )


@pytest.mark.parametrize(
    ("scope", "expected"),
    [
        ("real", 1),
        ("synthetic", 1),
        ("all", 2),
    ],
)
def test_log_scopes(tmp_path, scope, expected):
    with TestClient(make_app(tmp_path)) as client:
        response = client.post(
            URL,
            headers=AUTH,
            json={**WINDOW, "scope": scope},
        )

    assert response.status_code == 200

    result = response.json()

    assert result["matched"] == expected
    assert result["received"] == 2
    assert result["rejected"] == 0
    assert result["partial"] is False

    assert response.headers["cache-control"] == "no-store"

    for log in result["logs"]:
        assert log["message"] == "Database connection unavailable"
        assert isinstance(log["timestamp_ns"], str)


def test_service_and_environment_filter(tmp_path):
    with TestClient(make_app(tmp_path)) as client:
        response = client.post(
            URL,
            headers=AUTH,
            json={
                **WINDOW,
                "scope": "all",
                "service": "taskflow-backend",
                "environment": "sandbox",
            },
        )

    assert response.status_code == 200

    result = response.json()

    assert result["matched"] == 1
    assert result["logs"][0]["service"] == "taskflow-backend"


def test_partial_invalid_events(tmp_path):
    with TestClient(make_app(tmp_path, invalid=True)) as client:
        response = client.post(
            URL,
            headers=AUTH,
            json={**WINDOW, "scope": "all"},
        )

    assert response.status_code == 200

    result = response.json()

    assert result["rejected"] == 1
    assert result["matched"] == 2
    assert result["partial"] is True


def test_limit_reached(tmp_path):
    with TestClient(make_app(tmp_path)) as client:
        response = client.post(
            URL,
            headers=AUTH,
            json={
                **WINDOW,
                "scope": "all",
                "limit": 1,
            },
        )

    assert response.status_code == 200
    assert response.json()["limit_reached"] is True
    assert response.json()["partial"] is True


def test_unauthorized(tmp_path):
    with TestClient(make_app(tmp_path)) as client:
        response = client.post(URL, json=WINDOW)

    assert response.status_code == 401


def test_invalid_range(tmp_path):
    with TestClient(make_app(tmp_path)) as client:
        response = client.post(
            URL,
            headers=AUTH,
            json={**WINDOW, "end_ns": "1"},
        )

    assert response.status_code == 422


def test_loki_unavailable(tmp_path):
    with TestClient(make_app(tmp_path, status=503)) as client:
        response = client.post(
            URL,
            headers=AUTH,
            json=WINDOW,
        )

    assert response.status_code == 503
