import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from coffeeops.config import Settings
from coffeeops.main import create_app

AUTH = {
    "Authorization": "Bearer " + "a" * 64,
}


@pytest.fixture
def app(tmp_path):
    return create_app(
        settings=Settings(
            db_path=tmp_path / "security.db",
        ),
    )


@pytest.mark.parametrize(
    "headers",
    [
        {},
        {"Authorization": "Bearer invalid-token"},
        {"Authorization": "Basic invalid-token"},
    ],
)
def test_unauthorized_access(app, headers):
    with TestClient(app) as client:
        response = client.get(
            "/api/v1/incidents",
            headers=headers,
        )

    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"


def test_authorized_access(app):
    with TestClient(app) as client:
        response = client.get(
            "/api/v1/incidents",
            headers=AUTH,
        )

    assert response.status_code == 200
    assert response.json() == []


def test_write_endpoints_protected(app):
    incident_id = "inc-v1-" + "a" * 64

    with TestClient(app) as client:
        refresh = client.post(
            "/api/v1/incidents/refresh",
            json={
                "start_ns": "1796341843000000000",
                "end_ns": "1796341853000000000",
            },
        )

        update = client.patch(
            f"/api/v1/incidents/{incident_id}/status",
            json={"status": "RESOLVED"},
        )

    assert refresh.status_code == 401
    assert update.status_code == 401


def test_summary_protected(app):
    with TestClient(app) as client:
        assert client.get("/api/v1/summary").status_code == 401

        response = client.get(
            "/api/v1/summary",
            headers=AUTH,
        )

    assert response.status_code == 200


def test_missing_token_configuration(tmp_path, monkeypatch):
    monkeypatch.delenv(
        "COFFEEOPS_API_TOKEN",
        raising=False,
    )

    with pytest.raises(ValidationError):
        Settings(db_path=tmp_path / "incidents.db")


def test_validation_error_is_sanitized(app):
    marker = "sensitive-input-marker"

    with TestClient(app) as client:
        response = client.post(
            "/api/v1/incidents/refresh",
            headers=AUTH,
            json={
                "start_ns": marker,
                "end_ns": "123",
            },
        )

    assert response.status_code == 422
    assert marker not in response.text


@pytest.mark.parametrize(
    ("origin", "expected"),
    [
        ("http://127.0.0.1:5174", 200),
        ("https://untrusted.example", 400),
    ],
)
def test_cors_policy(app, origin, expected):
    with TestClient(app) as client:
        response = client.options(
            "/api/v1/incidents",
            headers={
                "Origin": origin,
                "Access-Control-Request-Method": "GET",
                "Access-Control-Request-Headers": "authorization",
            },
        )

    assert response.status_code == expected


def test_openapi_security_scheme(app):
    with TestClient(app) as client:
        schema = client.get("/openapi.json").json()

    security = schema["components"]["securitySchemes"]

    assert security["OperatorToken"]["scheme"] == "bearer"

    assert schema["paths"]["/api/v1/incidents"]["get"]["security"]


def test_health_remains_public(app):
    with TestClient(app) as client:
        assert client.get("/health").status_code == 200


def test_file_secret_configuration(tmp_path, monkeypatch):
    monkeypatch.delenv("COFFEEOPS_API_TOKEN", raising=False)

    secret = tmp_path / "COFFEEOPS_API_TOKEN"

    secret.write_text("b" * 64, encoding="ascii")

    settings = Settings(
        db_path=tmp_path / "incidents.db",
        _secrets_dir=tmp_path,
    )

    assert settings.api_token.get_secret_value() == "b" * 64
