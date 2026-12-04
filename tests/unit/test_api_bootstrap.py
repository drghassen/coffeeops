import sqlite3

import httpx
from fastapi.testclient import TestClient

from coffeeops.config import Settings
from coffeeops.main import create_app
from coffeeops.repositories.incidents import IncidentRepository


def make_app(tmp_path, loki_status=200):
    settings = Settings(
        db_path=tmp_path / "incidents.db",
        loki_url="http://loki:3100",
    )

    def handler(request):
        assert request.url.path == "/ready"

        return httpx.Response(loki_status)

    return create_app(
        settings=settings,
        loki_transport=httpx.MockTransport(handler),
    )


def test_liveness(tmp_path):
    with TestClient(make_app(tmp_path)) as client:
        response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_readiness(tmp_path):
    with TestClient(make_app(tmp_path)) as client:
        response = client.get("/ready")

    assert response.status_code == 200

    assert response.json() == {
        "status": "ready",
        "database": "ok",
        "loki": "ok",
    }


def test_loki_unavailable(tmp_path):
    app = make_app(tmp_path, loki_status=503)

    with TestClient(app) as client:
        readiness = client.get("/ready")
        liveness = client.get("/health")

    assert readiness.status_code == 503
    assert readiness.json()["loki"] == "unavailable"
    assert liveness.status_code == 200


def test_database_unavailable(tmp_path, monkeypatch):
    def fail_database(*args, **kwargs):
        raise sqlite3.OperationalError("internal database failure")

    app = make_app(tmp_path)

    monkeypatch.setattr(
        IncidentRepository,
        "list_incidents",
        fail_database,
    )

    with TestClient(app) as client:
        response = client.get("/ready")

    assert response.status_code == 503
    assert response.json()["database"] == "unavailable"
    assert "internal database failure" not in response.text


def test_openapi_contract(tmp_path):
    with TestClient(make_app(tmp_path)) as client:
        response = client.get("/openapi.json")

    assert response.status_code == 200

    paths = response.json()["paths"]

    assert "/health" in paths
    assert "/ready" in paths


def test_environment_configuration(tmp_path, monkeypatch):
    path = tmp_path / "configured.db"

    monkeypatch.setenv(
        "COFFEEOPS_DB_PATH",
        str(path),
    )

    monkeypatch.setenv(
        "COFFEEOPS_LOKI_URL",
        "http://loki:3100",
    )

    app = create_app()

    with TestClient(app) as client:
        assert client.get("/health").status_code == 200

    assert path.is_file()
