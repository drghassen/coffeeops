# Explorer Sentinel integration

The main-challenge application is [Explorer Sentinel](https://github.com/FediDrz/explorer_sentinel). CoffeeOps uses the [instrumented fork](https://github.com/drghassen/explorer_sentinel/tree/feat/coffeeops-integration), validated at immutable commit [`06e3d32da428fdcd86554e43364f470d499bbdfb`](https://github.com/drghassen/explorer_sentinel/tree/06e3d32da428fdcd86554e43364f470d499bbdfb). The upstream repository is not modified by this integration.

![Global CoffeeOps and Explorer Sentinel system architecture.](../../docs/diagrams/01-global-system-architecture.png)

*Figure 1 — Explorer Sentinel instrumentation, centralized collection and CoffeeOps incident analysis. [Open the editable SVG](../../docs/diagrams/01-global-system-architecture.svg).*

## Integration contract

Sentinel writes UTC JSON Lines records with the required fields `timestamp`, `level`, `service`, `environment`, `event`, `error_code`, `message` and `synthetic`. Optional fields are `request_id`, `dependency`, `http_status` and `exception_type`. The integration emits `environment=demo` and `synthetic=false` for observed application failures. Raw exception text and arbitrary browser messages are not recorded.

The JSONL field is **`service`**. Alloy parses that field into the Loki label **`service_name`**. They are not interchangeable: `service` remains in the stored JSON body, while `service_name` is a low-cardinality index label used by LogQL and CoffeeOps label validation.

The generic precursor contract remains available at [logging-contract.md](../taskflow/logging-contract.md), but the implementation inventory below is authoritative for the validated Sentinel commit.

## Verified source-line inventory

All line ranges were checked directly with `git show` against commit `06e3d32da428fdcd86554e43364f470d499bbdfb`. Each source link is pinned to that full SHA.

| Exact file | Function or component | Lines | Error type handled | Recording or transmission role | Immutable source |
|---|---|---:|---|---|---|
| `backend/coffeeops_logging.py` | `REQUEST_ID`, `normalize_request_id` | 12–23 | Missing, malformed or non-UUID request IDs | Holds request correlation in a context variable; preserves valid UUIDs and generates a UUID when input is invalid. | [L12–L23](https://github.com/drghassen/explorer_sentinel/blob/06e3d32da428fdcd86554e43364f470d499bbdfb/backend/coffeeops_logging.py#L12-L23) |
| `backend/coffeeops_logging.py` | `emit_error` | 26–83 | All instrumented backend and frontend-attributed errors | Builds sanitized structured records, adds optional correlation/dependency fields, serializes one JSON object per line, appends under a process lock and falls back to stderr if the file sink fails. | [L26–L83](https://github.com/drghassen/explorer_sentinel/blob/06e3d32da428fdcd86554e43364f470d499bbdfb/backend/coffeeops_logging.py#L26-L83) |
| `backend/main.py` | `db` | 39–65 | `DB_CONNECTION_FAILED`, `DB_QUERY_FAILED` | Observes PostgreSQL connection, query and transaction failures; records the `sentinel-postgres` dependency and converts failures to controlled HTTP behavior. | [L39–L65](https://github.com/drghassen/explorer_sentinel/blob/06e3d32da428fdcd86554e43364f470d499bbdfb/backend/main.py#L39-L65) |
| `backend/main.py` | MQTT connect, subscribe and disconnect callbacks | 72–106 | `MQTT_CONNECTION_FAILED`, `MQTT_SUBSCRIPTION_FAILED`, `MQTT_DISCONNECTED` | Observes broker connection lifecycle failures and attributes them to `sentinel-mqtt`. | [L72–L106](https://github.com/drghassen/explorer_sentinel/blob/06e3d32da428fdcd86554e43364f470d499bbdfb/backend/main.py#L72-L106) |
| `backend/main.py` | `on_message` | 108–138 | `TELEMETRY_VALIDATION_FAILED`, `TELEMETRY_PROCESSING_FAILED` | Validates incoming MQTT payloads with the application schema; rejects invalid telemetry and records sanitized validation or unexpected-processing failures. | [L108–L138](https://github.com/drghassen/explorer_sentinel/blob/06e3d32da428fdcd86554e43364f470d499bbdfb/backend/main.py#L108-L138) |
| `backend/main.py` | `database_failure_handler`, `request_observability` middleware | 152–197 | `BACKEND_RUNTIME_ERROR`, `HTTP_5xx` | Normalizes `X-Request-ID`, scopes it to request processing, records unhandled exceptions and server responses, returns the ID in the response, then resets context. | [L152–L197](https://github.com/drghassen/explorer_sentinel/blob/06e3d32da428fdcd86554e43364f470d499bbdfb/backend/main.py#L152-L197) |
| `backend/main.py` | `ClientErrorReport`, `POST /api/client-errors` | 200–280 | `FRONTEND_RUNTIME_ERROR`, `API_REQUEST_FAILED` | Enforces content type, 4 KiB body limit, strict schema and a process-local rate limit; writes sanitized frontend-attributed records and preserves a supplied request UUID for API failures. | [L200–L280](https://github.com/drghassen/explorer_sentinel/blob/06e3d32da428fdcd86554e43364f470d499bbdfb/backend/main.py#L200-L280) |
| `backend/main.py` | `POST /api/scenario` | 288–315 | `MQTT_DISCONNECTED`, `MQTT_PUBLISH_FAILED` | Records inability to deliver a scenario when the broker is unavailable or the MQTT client rejects publication, then returns HTTP 503. | [L288–L315](https://github.com/drghassen/explorer_sentinel/blob/06e3d32da428fdcd86554e43364f470d499bbdfb/backend/main.py#L288-L315) |
| `frontend/src/telemetry.js` | Request ID and browser reporting helpers | 1–45 | `FRONTEND_RUNTIME_ERROR`, `API_REQUEST_FAILED` report transport failures | Generates browser UUIDs, sends minimal same-origin reports with `keepalive`, installs global error/rejection handlers and ensures reporting cannot interrupt the application. | [L1–L45](https://github.com/drghassen/explorer_sentinel/blob/06e3d32da428fdcd86554e43364f470d499bbdfb/frontend/src/telemetry.js#L1-L45) |
| `frontend/src/main.jsx` | `post` | 13–52 | Network failures, HTTP 5xx responses, invalid JSON responses | Adds `X-Request-ID` to application requests, reports failed API calls with the same ID and status, and reports response parsing failures as runtime errors. | [L13–L52](https://github.com/drghassen/explorer_sentinel/blob/06e3d32da428fdcd86554e43364f470d499bbdfb/frontend/src/main.jsx#L13-L52) |
| `frontend/src/main.jsx` | `AppErrorBoundary`, reporting initialization | 67–106 | React render failures and global browser runtime failures | Reports error-boundary failures, renders a safe fallback, installs global reporting before mounting and wraps the application in the boundary. | [L67–L106](https://github.com/drghassen/explorer_sentinel/blob/06e3d32da428fdcd86554e43364f470d499bbdfb/frontend/src/main.jsx#L67-L106) |
| `compose.coffeeops.yaml` | Sentinel API integration overlay | 1–11 | JSONL transport configuration, not an error handler | Sets `COFFEEOPS_LOG_FILE` and bind-mounts the pre-created shared file into the API container without automatic host-path creation. | [L1–L11](https://github.com/drghassen/explorer_sentinel/blob/06e3d32da428fdcd86554e43364f470d499bbdfb/compose.coffeeops.yaml#L1-L11) |

PostgreSQL, Mosquitto and Node-RED are dependencies, not native log producers in this pipeline. Their failures are observed and recorded by the instrumented Sentinel application. CoffeeOps does not collect their own service log streams.

## Frontend and request correlation

The React client generates one UUID per instrumented POST and sends it as `X-Request-ID`. The FastAPI middleware accepts a valid UUID or replaces an invalid/missing value, stores it in request-local context and returns it in the response. A server-side dependency failure and its HTTP 5xx record therefore carry the same ID. When the browser receives that 5xx, it posts an `API_REQUEST_FAILED` report with the original UUID, producing a frontend-attributed event that CoffeeOps can correlate with the backend chain.

Global `error` and `unhandledrejection` handlers and the React error boundary report only the predefined `FRONTEND_RUNTIME_ERROR` kind. The reporting endpoint rejects extra fields and arbitrary messages. Reporting is best effort: a 204 response means the report was accepted by the endpoint, not that end-to-end durable delivery is proven.

![Explorer Sentinel Simulation Lab in its healthy baseline.](../../docs/evidence/screenshots/01-sentinel-simulator.png)

*Figure 2 — The instrumented main application and its Node-RED/MQTT simulation context.*

![Browser network evidence for a scenario HTTP 503 and accepted client error report.](../../docs/evidence/screenshots/04-browser-error-reporting.png)

*Figure 3 — Controlled broker outage: the scenario request returns HTTP 503 and the correlated client report returns HTTP 204.*

## Backend failure observation

The database wrapper distinguishes PostgreSQL connection failures from query/transaction failures and records the dependency as `sentinel-postgres`. MQTT callbacks observe connection rejection, subscription failure and unexpected disconnects. The scenario endpoint separately records broker unavailability or publication failure. MQTT telemetry is validated before state updates and persistence; schema rejection produces `TELEMETRY_VALIDATION_FAILED`, while unexpected processing errors produce `TELEMETRY_PROCESSING_FAILED`.

These records are application observations. They do not imply native PostgreSQL, Mosquitto or Node-RED log ingestion.

## JSONL, Alloy and Loki data path

1. `START.ps1` creates `coffeeops/data/logs/sentinel-backend.jsonl` if absent and never truncates an existing file.
2. The Sentinel overlay bind-mounts that file at `/var/log/coffeeops/sentinel-backend.jsonl` and supplies the path through `COFFEEOPS_LOG_FILE`.
3. `emit_error` appends one sanitized JSON object per line and flushes the stream.
4. CoffeeOps mounts `data/logs` read-only into Alloy. `loki.source.file` discovers `*.jsonl`; the processing stage parses the timestamp and maps JSON `service` to the `service_name` label.
5. Alloy pushes records to Loki. Loki uses filesystem-backed persistent storage and is configured for seven-day retention; retention over the full duration was not tested.
6. Grafana and the CoffeeOps API issue historical LogQL queries. CoffeeOps validates events and labels, fingerprints errors, correlates request IDs, applies deterministic RCA rules, selects severity/runbooks and persists incident snapshots and lifecycle state in SQLite.

![Grafana Alloy component graph for the CoffeeOps file-to-Loki pipeline.](../../docs/evidence/screenshots/05-alloy-pipeline.png)

*Figure 4 — Read-only file collection, JSON processing and Loki transmission in the validated local deployment.*

## Historical consultation and diagnosis

Operators can use Grafana for raw LogQL investigation or the CoffeeOps Historical Log Explorer for bounded UTC searches by environment, service and real/synthetic scope. Incident analysis is operator-triggered. It correlates events with the same request ID within the engine's window and presents evidence, symptoms, a suspected component, severity, confidence and a runbook. RCA is a rule-based hypothesis, not proof of causation, and remediation remains manual.

The strongest recorded example is the real MQTT chain `MQTT_DISCONNECTED` → `HTTP_503` → `API_REQUEST_FAILED`: three correlated events, two producing services, rule `MQTT_CONNECTIVITY`, HIGH severity, MEDIUM confidence and runbook RB-005. Its 14.768 ms interval is the observed first-to-last event span, not MTTR or detection latency.

## Deployment

Use adjacent clones named `coffeeops` and `explorer_sentinel`, with Sentinel detached at the validated SHA, then run CoffeeOps `START.ps1`. The overlay references `../coffeeops/data/logs/sentinel-backend.jsonl`, so the startup script creates the file before the Sentinel API starts. The two Compose projects remain on separate networks.

See the [main README](../../README.md), [demo guide](../../docs/DEMO.md), [recorded validation](../../docs/evidence/sentinel-validation.md) and [challenge compliance matrix](../../docs/CHALLENGE-COMPLIANCE.md). For integration changes, coordinate with the original application owner; do not overwrite the upstream repository or its main branch.
