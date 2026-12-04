import json

import httpx
import pytest

from coffeeops.clients.loki import LokiQueryError, fetch_errors

START = 1796340000000000000
END = START + 10_000_000_000


def make_line():
    return json.dumps(
        {
            "timestamp": "2026-12-03T23:20:00Z",
            "level": "ERROR",
            "service": "taskflow-backend",
            "environment": "sandbox",
            "event": "database.connection_failed",
            "error_code": "DB_CONNECTION_FAILED",
            "message": "Database unavailable",
            "synthetic": True,
        }
    )


def make_response(values):
    return {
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


def make_client(payload, status=200):
    def handler(request):
        return httpx.Response(status, json=payload)

    return httpx.Client(
        base_url="http://loki:3100",
        transport=httpx.MockTransport(handler),
    )


def test_fetch_valid_events():
    payload = make_response(
        [
            [str(START + 200), make_line()],
            [str(START + 100), make_line()],
        ]
    )

    with make_client(payload) as client:
        result = fetch_errors(client, START, END)

    assert result.received == 2
    assert result.rejected == 0
    assert len(result.events) == 2
    assert result.events[0].timestamp_ns == START + 100


def test_invalid_line_is_rejected():
    payload = make_response(
        [
            [str(START + 100), "invalid JSON"],
            [str(START + 200), make_line()],
        ]
    )

    with make_client(payload) as client:
        result = fetch_errors(client, START, END)

    assert result.received == 2
    assert result.rejected == 1
    assert len(result.events) == 1


def test_label_mismatch_is_rejected():
    payload = make_response([[str(START + 100), make_line()]])

    payload["data"]["result"][0]["stream"]["service_name"] = "incorrect"

    with make_client(payload) as client:
        result = fetch_errors(client, START, END)

    assert result.rejected == 1
    assert not result.events


def test_empty_response():
    with make_client(make_response([])) as client:
        result = fetch_errors(client, START, END)

    assert result.received == 0
    assert result.rejected == 0
    assert not result.events
    assert not result.limit_reached


def test_limit_reached():
    payload = make_response([[str(START + 100), make_line()]])

    with make_client(payload) as client:
        result = fetch_errors(client, START, END, limit=1)

    assert result.limit_reached is True


def test_loki_http_failure():
    with make_client({}, status=503) as client, pytest.raises(LokiQueryError):
        fetch_errors(client, START, END)


def test_invalid_loki_response():
    with make_client({"invalid": True}) as client, pytest.raises(LokiQueryError):
        fetch_errors(client, START, END)


def test_invalid_time_range():
    with make_client({}) as client, pytest.raises(ValueError):
        fetch_errors(client, END, START)
