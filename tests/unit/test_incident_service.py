import json

import httpx
import pytest

from coffeeops.clients.loki import LokiQueryError
from coffeeops.repositories.incidents import IncidentRepository
from coffeeops.services.incidents import (
    IncompleteBatchError,
    refresh_incidents,
)

START = 1796341843000000000
END = START + 10_000_000_000


def make_line():
    return json.dumps(
        {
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
    )


def make_client(values, status=200):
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
                    "values": values,
                }
            ],
        },
    }

    def handler(_request):
        return httpx.Response(
            status,
            json=payload,
        )

    return httpx.Client(
        base_url="http://loki:3100",
        transport=httpx.MockTransport(handler),
    )


def test_refresh_and_replay(tmp_path):
    repository = IncidentRepository(tmp_path / "incidents.db")

    values = [[str(START + 632_000_000), make_line()]]

    with make_client(values) as client:
        first = refresh_incidents(client, repository, START, END)

        assert first.received == 1
        assert first.incident_count == 1

        record = first.records[0]

        assert record.snapshot["severity"] == "HIGH"

        updated = repository.set_status(
            record.incident_id,
            "ACKNOWLEDGED",
        )

        replayed = refresh_incidents(client, repository, START, END)

    assert replayed.records == (updated,)
    assert len(repository.list_incidents()) == 1


def test_empty_batch(tmp_path):
    repository = IncidentRepository(tmp_path / "incidents.db")

    with make_client([]) as client:
        result = refresh_incidents(client, repository, START, END)

    assert result.received == 0
    assert result.incident_count == 0
    assert repository.list_incidents() == ()


def test_invalid_batch_is_not_persisted(tmp_path):
    repository = IncidentRepository(tmp_path / "incidents.db")

    values = [
        [str(START + 100), make_line()],
        [str(START + 200), "invalid JSON"],
    ]

    with make_client(values) as client, pytest.raises(IncompleteBatchError):
        refresh_incidents(client, repository, START, END)

    assert repository.list_incidents() == ()


def test_saturated_batch_is_not_persisted(tmp_path):
    repository = IncidentRepository(tmp_path / "incidents.db")

    values = [[str(START + 100), make_line()]]

    with make_client(values) as client, pytest.raises(IncompleteBatchError):
        refresh_incidents(
            client,
            repository,
            START,
            END,
            limit=1,
        )

    assert repository.list_incidents() == ()


def test_loki_failure_is_not_empty_result(tmp_path):
    repository = IncidentRepository(tmp_path / "incidents.db")

    with make_client([], status=503) as client, pytest.raises(LokiQueryError):
        refresh_incidents(client, repository, START, END)

    assert repository.list_incidents() == ()
