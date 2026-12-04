# Explorer Sentinel — recorded integration evidence

**Date:** 4 December 2026 (UTC event timestamps)  
**Environment:** local Windows / Docker Desktop demo  
**Implementation checkpoints:** CoffeeOps `a314203`; Explorer Sentinel `06e3d32da428fdcd86554e43364f470d499bbdfb`.

This report summarizes observed terminal output and browser validation from the competition. It is not a fresh automated test run. Earlier synthetic validation reports remain separate.

![Validated real MQTT failure investigation.](../diagrams/03-real-mqtt-failure-investigation.png)

*Figure 1 — Controlled Mosquitto outage, three-event cross-service chain, historical investigation, CoffeeOps diagnosis and manual resolution. [Open the editable SVG](../diagrams/03-real-mqtt-failure-investigation.svg). The 14.768 ms value is an event span, not detection latency, MTTR or outage duration.*

## End-to-end evidence

| Test | Observed results |
|---|---|
| Database outage | 9 accepted events, 8 incident snapshots; DB_CONNECTIVITY, HIGH severity, MEDIUM confidence; recovery verified by fresh telemetry and database writes. A correlated server-side HTTP 503 was recorded, but the client response was not independently confirmed. |
| MQTT outage | 3 accepted events, 2 snapshots; direct API HTTP 503; MQTT_CONNECTIVITY, HIGH severity, MEDIUM confidence; connection restored. |
| Invalid telemetry | One real TELEMETRY_VALIDATION_FAILED event accepted; TELEMETRY_VALIDATION, MEDIUM severity/confidence; invalid temperature 999 absent from database, valid telemetry continued. |
| Browser runtime errors | Two real FRONTEND_RUNTIME_ERROR events accepted; two FRONTEND_RUNTIME snapshots, MEDIUM severity/confidence. |
| Cross-service MQTT failure | Four accepted events in the successful test interval, zero rejected, no partial result; three events with the same request ID, one independent disconnect event. |

## Cross-service chain (T05)

Request ID: `80f3e346-26c9-477f-9be6-2a5ed091f7a7`

Incident ID: `inc-v1-00253f02953250c88e02f0ffdd2f10175c101b0690e3d6c1c447191d05b4d661`

| UTC timestamp | Producing service | Error code |
|---|---|---|
| 2026-12-04T03:22:50.134641Z | sentinel-backend | MQTT_DISCONNECTED |
| 2026-12-04T03:22:50.137404Z | sentinel-backend | HTTP_503 |
| 2026-12-04T03:22:50.149409Z | sentinel-frontend | API_REQUEST_FAILED |

Browser Network: healthy scenario HTTP 200; failure scenario HTTP 503; client error report HTTP 204. Historical search returned `received=4`, `accepted=4`, `rejected=0`, `matched=4`, `partial=false`. The fourth event was an independent MQTT disconnect at 03:22:41.121864Z.

Diagnostic: `MQTT_CONNECTIVITY`, suspected component `sentinel-mqtt`, severity HIGH, confidence MEDIUM, runbook RB-005. One evidence event, two symptom events, two producing services, 14.768 ms event span. This span measures neither end-to-end analysis latency nor outage duration.

Recorded quality gates:

```text
PASS: Cross-service correlation
PASS: Multi-service incident intelligence
PASS: Incident acknowledged
PASS: Real incident persisted
PASS: No duplicates, status preserved
PASS: Incident lifecycle completed
PASS: Both platforms operational
PASS: Frontend build from Git index
```

## Snapshot aggregates before lifecycle update

```text
scope=real, environment=demo
unique_events=19
total_incidents=15
multiservice_incidents=1
affected_services=2
open_incidents=15
high_incidents=12
medium_incidents=3
```

These are snapshot aggregates, not a count of distinct underlying outages or all raw log entries. The selected multi-service snapshot was then acknowledged, persisted across API recreation, replayed without duplication, and resolved. API readiness confirmed database and Loki connectivity. Sentinel health confirmed MQTT connectivity.

## Later visual-evidence checkpoint

The initial checkpoint above remains the source for the 19 real events and 15 real incident snapshots. Later screenshots cover a wider interval: the log search received and accepted 24 records, matched 20 real records and rejected none; analysis processed 18 snapshots across all scopes, while the later Incident Explorer displayed 16 matching real snapshots. The Grafana total of 24 contains those 20 real Sentinel records plus four older synthetic TaskFlow records. These later counters do not replace the initial checkpoint.

The complete, captioned set of 15 original screenshots is indexed in the [visual evidence gallery](screenshots/README.md). The files were reviewed for publication: no operator token, Grafana password or other credential is visible. Local URLs, request UUIDs and incident IDs are retained as non-secret technical evidence.

## Additional validation

- CoffeeOps unit tests: 141 passed; statement coverage 97.24% (689 statements, 19 missed); Ruff passed.
- Five CoffeeOps containers: non-root, non-privileged, all capabilities dropped, no-new-privileges; API and web read-only rootfs. No OOM kills or restarts in the recorded inspection.
- Startup script executed successfully in the existing environment; frontend lint/build passed from Git index export.
- Two public repositories pushed successfully. The original teammate repository was not modified by this delivery.

At this recorded local checkpoint, fresh-machine startup, `STOP.ps1` execution, full seven-day retention, production load, public deployment and official submission acceptance were not yet verified. Public HTTPS deployment was subsequently validated on AWS; see [AWS deployment](../AWS_DEPLOYMENT.md). The other limitations remain, and no exhaustive security-testing claim is made.
