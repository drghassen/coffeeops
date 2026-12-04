# Architecture and engineering decisions

## Deployment boundaries

Two adjacent repositories, two Compose projects, no shared Docker network required. The Sentinel overlay `compose.coffeeops.yaml` mounts the pre-created `../coffeeops/data/logs/sentinel-backend.jsonl` file into the Sentinel API. Alloy reads the parent log directory through a read-only mount. The browser reports sanitized frontend errors to Sentinel's `/api/client-errors` endpoint; Sentinel writes them with JSON field `service=sentinel-frontend`. Backend events use `service=sentinel-backend`. Alloy derives the Loki label `service_name` from that JSON field. Dependency names identify the suspected component, not the process that emitted the record.

| Component | Role | Persistence |
|---|---|---|
| Sentinel API | Error instrumentation and JSONL writer | Shared host file |
| Alloy | JSON parsing, UTC timestamp and low-cardinality labels | `alloy_data` |
| Loki | Historical log storage and queries | `loki_data` |
| Grafana | Provisioned log investigation dashboard | `grafana_data` |
| CoffeeOps API | Validation, correlation, RCA, triage and status API | `api_data` (SQLite) |
| CoffeeOps web | React console, Nginx same-origin reverse proxy | No incident state stored in browser |

The default host ports are loopback-only. CoffeeOps uses four Compose files (`compose.yaml`, `compose.override.yaml`, `compose.api.yaml`, `compose.web.yaml`) and Sentinel uses its base Compose file plus the integration overlay. See the root README for startup. The AWS demo preserves the internal application boundary and adds an AWS Security Group plus HTTPS ingress for CoffeeOps/Grafana on 443 and the Basic-authenticated Explorer Sentinel UI on 8443; see [AWS deployment](AWS_DEPLOYMENT.md).

## Observability path

![Three correlated Sentinel errors in Grafana Loki.](evidence/screenshots/06-loki-correlated-errors.png)

*Figure 1 — LogQL filtered by the shared request ID returns the backend dependency failure, backend HTTP 503 and frontend API failure.*

![Grafana dashboard overview across all retained demo records.](evidence/screenshots/07-grafana-overview.png)

*Figure 2 — The 24 displayed errors include 20 real Sentinel records and four older synthetic TaskFlow records; the five labels are not five real Sentinel producers.*

![Structured JSON error history in Grafana.](evidence/screenshots/08-grafana-error-history.png)

*Figure 3 — Loki retains the JSON `service` field while Alloy indexes the corresponding `service_name` label.*

## Incident engine

![CoffeeOps incident intelligence engine.](diagrams/02-incident-intelligence-engine.png)

*Figure 4 — Bounded historical query, strict validation, deterministic correlation and RCA, runbook selection, persistent snapshots and operator-controlled lifecycle. [Open the editable SVG](diagrams/02-incident-intelligence-engine.svg).*

Validation rejects malformed events and checks relevant Loki labels. Query range is bounded to seven days with a maximum of 1,000 events per request; no pagination is implemented. Refresh rejects incomplete or invalid batches. Log Explorer exposes partial results explicitly. Fingerprints derive from stable environment, service, event, error code and synthetic status rather than volatile text. Correlation is scoped by environment and synthetic status, with a maximum five-minute window measured from the first event in a group. Events without request IDs are standalone. Snapshot identity depends on the exact event set, so replay is idempotent for that set; overlapping ranges with different event sets can yield additional snapshots.

RCA rules identify explicit database connectivity/query, frontend runtime, MQTT connectivity and telemetry validation signals. Competing candidates can produce an ambiguous diagnosis; unsupported signals produce an unknown diagnosis. Severity is independent of RCA confidence. Runbooks provide investigation, remediation and verification steps but do not execute remediation.

## Example: real MQTT outage

```mermaid
sequenceDiagram
    actor O as Operator
    participant M as Mosquitto
    participant F as Sentinel browser
    participant B as Sentinel API
    participant J as JSONL
    participant A as Alloy
    participant L as Loki
    participant C as CoffeeOps API
    O->>M: Stop broker (controlled test)
    F->>B: POST /api/scenario + X-Request-ID
    B->>J: MQTT_DISCONNECTED
    B->>J: HTTP_503 (same ID)
    B-->>F: HTTP 503
    F->>B: POST /api/client-errors (same ID)
    B->>J: API_REQUEST_FAILED (frontend attribution)
    B-->>F: HTTP 204
    A->>J: Tail file
    A->>L: Ship structured events
    O->>C: Analyze selected interval
    C->>L: Query historical errors
    L-->>C: Correlated evidence
    C-->>O: HIGH severity / MEDIUM confidence / RB-005
    O->>M: Restore broker
```

The asynchronous MQTT disconnect callback can produce an additional independent event without a request ID. That event is not part of the three-event request chain. The recorded chain spans 14.768 ms from first to last event; ingestion and analysis occur separately.

## API surface

Default local port 8001, or the same-origin console proxy on port 5174. `/health` and `/ready` are unauthenticated health endpoints; application endpoints below require the operator bearer token.

| Method | Path | Role |
|---|---|---|
| POST | `/api/v1/logs/search` | Historical error search |
| POST | `/api/v1/incidents/refresh` | Analyze an explicit UTC interval |
| GET | `/api/v1/incidents` | List incident snapshots |
| GET | `/api/v1/incidents/{id}` | Inspect one snapshot |
| PATCH | `/api/v1/incidents/{id}/status` | Manual status update |
| GET | `/api/v1/summary` | Aggregate incident statistics |

The incident refresh operates across all scopes in the submitted interval. Log search can select real, synthetic or all events. SQLite persists snapshot metadata rather than the raw diagnostic message text, which is available from Loki during its retention period. See the existing [engine notes](architecture/incident-engine.md) for earlier design documentation.
