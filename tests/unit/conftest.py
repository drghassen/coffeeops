import pytest


@pytest.fixture(autouse=True)
def configure_test_token(monkeypatch):
    monkeypatch.setenv("COFFEEOPS_API_TOKEN", "a" * 64)
