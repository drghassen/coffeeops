# Validation and test procedures

## Recorded test results

| ID | Controlled failure | Expected and observed diagnostic | Result |
|---|---|---|---|
| T01 | Stop Sentinel PostgreSQL | DB_CONNECTIVITY / RB-001 | PASS |
| T02 | Stop Mosquitto, submit scenario through API | MQTT_CONNECTIVITY / RB-005, HTTP 503 | PASS |
| T03 | Publish invalid IoT telemetry | TELEMETRY_VALIDATION / RB-006 | PASS |
| T04 | Trigger browser runtime error | FRONTEND_RUNTIME / RB-003 | PASS |
| T05 | Stop Mosquitto, submit scenario from actual browser | MQTT_CONNECTIVITY / RB-005, 3 correlated events across 2 services | PASS |

These tests intentionally induced real failures in the integrated local demo. Events are marked `synthetic=false`, distinct from the earlier synthetic logging validation. T01 logged HTTP 503 on the server; the client-side response was not independently confirmed, and a response delay was observed. T04 verified global browser handlers, not the React error boundary. T05 is the recommended jury demo because the HTTP response and the correlated chain were independently observed.

## Unit tests and lint

Run from the CoffeeOps repository on a development machine with Python 3.12 and uv installed:

```powershell
Set-Location apps/api
$env:PYTHONPATH = (Get-Location).Path
uv run --locked ruff check --config pyproject.toml coffeeops ../../tests/unit
uv run --locked python -m pytest ../../tests/unit --cov=coffeeops --cov-report=term-missing
```

Recorded: Ruff passed, 141 tests passed, 689 statements with 19 missed (97.24% statement coverage). This coverage applies to the CoffeeOps Python API, not the entire integrated system. The frontend Docker build runs lint and build; a separate build from exported Git-index files passed after correcting an ignored source directory.

## Integration checks

Run from CoffeeOps with both stacks started. The following operations are deliberately disruptive to the local demo only; do not run them on a shared or production environment. Restore affected services even if a test fails.

```powershell
$coffeeops = (Get-Location).Path
$sentinel = Join-Path (Split-Path $coffeeops -Parent) 'explorer_sentinel'
$sc = @('-f', "$sentinel/compose.yaml", '-f', "$sentinel/compose.coffeeops.yaml")
Invoke-RestMethod http://127.0.0.1:8000/api/health
Invoke-RestMethod http://127.0.0.1:8001/ready
```

- T01: stop `db`, submit a scenario command or observe telemetry processing, inspect backend DB failure records; restart `db`, check `pg_isready` and fresh telemetry. Do not expect a strict client response time.
- T02: stop `mqtt`, confirm `mqtt=false`, submit a scenario through `/api/scenario`, observe HTTP 503; restart `mqtt` and confirm connectivity.
- T03: from a test MQTT client on the Sentinel network, publish an otherwise valid telemetry payload with temperature 999 to `sentinel/telemetry`. Verify validation error and rejection of invalid telemetry; confirm normal data continues. Do not substitute invented payload fields: use the actual Sentinel telemetry schema.
- T04: in the Sentinel browser DevTools Console, execute `setTimeout(() => { throw new Error('CoffeeOps demo runtime test'); }, 0)`; inspect the sanitized frontend error in CoffeeOps. This is a deliberately induced real browser exception.
- T05: follow [the complete demo](DEMO.md) to verify the browser/backend error chain, recovery and incident lifecycle.

Use the UTC interval covering each test in CoffeeOps Log Explorer, select real/demo scope and inspect the corresponding error codes. Analyze the interval and verify the expected rule and runbook. The real/synthetic filter applies to historical search; analysis processes the submitted interval across scopes.

## Persistence and replay checks

For a real incident, acknowledge it in the console; recreate the CoffeeOps API container without deleting volumes; verify the same incident ID, three events and ACKNOWLEDGED status. Reanalyze the exact same interval and confirm the incident count, unique event count and status remain unchanged. After application recovery, mark RESOLVED and verify through the incident API. All of these checks passed in the recorded environment.

See [Sentinel integration validation](evidence/sentinel-validation.md) for the measured results. Earlier synthetic and Grafana validation documents remain available in `docs/evidence/`.

## AWS EC2 deployment validation

The public EC2 deployment was validated separately from the local controlled-failure tests above. This checkpoint confirms deployment and imported-data behavior; it is not a rerun of T01–T05 on the public instance.

| Check | Recorded result |
|---|---|
| Running containers | 10 |
| Unexpected container restarts at initial validation | 0 |
| OOM-killed containers at initial validation | 0 |
| CoffeeOps readiness | HTTP 200 |
| Loki readiness | HTTP 200 |
| Grafana database | OK |
| Sentinel API health | OK |
| MQTT connectivity | `true` |
| Web-to-API authenticated communication | PASS |
| CoffeeOps/Grafana public HTTPS connectivity | PASS |
| External TLS certificate verification | PASS |
| CoffeeOps operator-token authentication | PASS |
| Grafana administrator authentication | PASS |
| Sentinel HTTP Basic Authentication | PASS |
| Imported real events | 20 |
| Events ingested into Loki | 20 |
| Reconstructed incidents | 16 |
| Affected producer services | 2 |
| Multi-service incidents | 1 |
| HIGH severity incidents | 13 |
| MEDIUM severity incidents | 3 |
| Synthetic events in imported dataset | 0 |

The public HTTPS checks were performed from an external Windows workstation with certificate verification enabled. CoffeeOps operator-token authentication, Grafana administrator authentication and Sentinel HTTP Basic Authentication passed with the documented AWS credentials; Sentinel returned HTTP 401 for unauthenticated and invalid credentials. An exhaustive interactive browser walkthrough was not run during the final release pass. The historical JSONL evidence was imported into Loki, while CoffeeOps used a fresh SQLite database. Incident lifecycle state was therefore not migrated: all 16 reconstructed incidents started as `OPEN`, even though local evidence includes a previously resolved incident.

These are point-in-time deployment results. No production load, long-duration availability, failover, backup/restore or certificate renewal success is inferred. The Certbot renewal dry-run and final host-side inspection remain unexecuted because the available SSH key requires an interactive passphrase. See [AWS deployment](AWS_DEPLOYMENT.md) for topology, operational verification and remaining work.
