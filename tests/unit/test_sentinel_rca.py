import json

import pytest

from coffeeops.clients.loki import LokiEvent
from coffeeops.engine.correlation import CorrelationGroup
from coffeeops.engine.triage import assess_incident
from coffeeops.models.event import parse_event


def make_event(code, offset=0, dependency="sentinel-mqtt"):
    payload = {
        "timestamp": "2026-12-04T02:59:35Z",
        "level": "ERROR",
        "service": "sentinel-backend",
        "environment": "demo",
        "event": "dependency_failure",
        "error_code": code,
        "message": "Controlled unit test event",
        "synthetic": True,
        "dependency": dependency,
        "request_id": "d51f2c58-4044-4c33-adf6-16019c797245",
    }

    return LokiEvent(
        timestamp_ns=1796353175000000000 + offset,
        event=parse_event(json.dumps(payload)),
    )


@pytest.mark.parametrize(
    "code",
    [
        "MQTT_DISCONNECTED",
        "MQTT_CONNECTION_FAILED",
        "MQTT_PUBLISH_FAILED",
        "MQTT_SUBSCRIPTION_FAILED",
    ],
)
def test_mqtt_diagnostic(code):
    group = CorrelationGroup(events=(make_event(code),))
    result = assess_incident(group)

    assert result.diagnostic.rule_id == "MQTT_CONNECTIVITY"
    assert result.diagnostic.suspected_component == "sentinel-mqtt"
    assert result.diagnostic.confidence == "MEDIUM"
    assert result.runbook.runbook_id == "RB-005"
    assert result.severity == "HIGH"


def test_same_mqtt_family_is_not_ambiguous():
    group = CorrelationGroup(
        events=(
            make_event("MQTT_DISCONNECTED"),
            make_event("MQTT_PUBLISH_FAILED", offset=1000000),
        )
    )

    result = assess_incident(group)

    assert result.diagnostic.rule_id == "MQTT_CONNECTIVITY"
    assert len(result.diagnostic.evidence) == 2


def test_distinct_failure_families_remain_ambiguous():
    group = CorrelationGroup(
        events=(
            make_event("MQTT_DISCONNECTED"),
            make_event(
                "DB_CONNECTION_FAILED",
                offset=1000000,
                dependency="sentinel-postgres",
            ),
        )
    )

    result = assess_incident(group)

    assert result.diagnostic.rule_id == "AMBIGUOUS"


def test_telemetry_validation_diagnostic():
    group = CorrelationGroup(events=(make_event("TELEMETRY_VALIDATION_FAILED"),))

    result = assess_incident(group)

    assert result.diagnostic.rule_id == "TELEMETRY_VALIDATION"
    assert result.diagnostic.suspected_component == "sentinel-backend"
    assert result.runbook.runbook_id == "RB-006"
    assert result.severity == "MEDIUM"
