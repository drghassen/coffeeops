# CoffeeOps

**Cross-service error observability and incident intelligence for Nuit de l'Info 2026**

Challenge: [Un café, deux sucres, trois erreurs dans les logs](https://www.nuitdelinfo.com/defis/01a20815-a15b-7ef3-a499-50a07046966a)

CoffeeOps turns application errors into searchable historical logs, correlated incident snapshots and actionable diagnostic guidance. It is integrated with Explorer Sentinel, an IoT-enabled expedition monitoring application developed for the main challenge. CoffeeOps monitors technical failures rather than expedition safety alerts.

## What it delivers

- Structured UTC error events with service, error code, diagnostic message, environment and optional request ID.
- Centralized collection through Grafana Alloy and historical storage in Grafana Loki; Grafana provides a separate investigation dashboard.
- Historical Log Explorer with time-range, environment, service and real/synthetic scope filters.
- Deterministic incident fingerprinting, request-ID correlation, severity assessment, rule-based root-cause hypotheses and investigation runbooks.
- Operator console with incident timeline, evidence, symptoms and manual OPEN / ACKNOWLEDGED / RESOLVED lifecycle.
- Bearer-protected FastAPI, persistent SQLite incident snapshots and Docker Compose deployment.

## Architecture

```mermaid
flowchart TD
    subgraph S[Explorer Sentinel]
        F[React PWA] -->|HTTP + request ID / client error report| B[FastAPI]
        B <-->|SQL| P[(PostgreSQL)]
        B <-->|MQTT| M[Mosquitto]
        N[Node-RED simulator] <-->|MQTT| M
    end
    B -->|Structured error events| J[(Shared JSONL file)]
    J -->|Read-only collection| A[Grafana Alloy]
    A --> L[(Grafana Loki)]
    G[Grafana] -->|LogQL| L
    subgraph C[CoffeeOps]
        W[React / Nginx console] -->|Bearer API| E[FastAPI + incident engine]
        E -->|Historical queries| L
        E <--> D[(SQLite incident snapshots)]
    end
```

See [architecture details](docs/ARCHITECTURE.md). Database and MQTT failures are observed by the instrumented application; native PostgreSQL, Mosquitto and Node-RED log streams are not collected by this integration.

## Quick start (Windows)

Prerequisites: Git, Windows PowerShell 5.1 or compatible PowerShell, Docker Desktop with Linux containers and Docker Compose v2, network access to the image/package registries, and free local ports 1880, 3000, 3100, 5173, 5174, 8000, 8001 and 12345. The tested setup used Docker 29.0.1 and Compose v2.40.3-desktop.1. Use the default port configuration with the current scripts.

Clone both repositories into the same parent directory. Use the instrumented Sentinel branch, not the original application's default branch.

```powershell
New-Item -ItemType Directory -Path nuitinfo26
Set-Location nuitinfo26
git clone https://github.com/drghassen/coffeeops.git
git clone --branch feat/coffeeops-integration https://github.com/drghassen/explorer_sentinel.git
Set-Location explorer_sentinel
git checkout --detach 06e3d32da428fdcd86554e43364f470d499bbdfb
Set-Location ../coffeeops
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\START.ps1
```

The startup script prepares the missing local `.env`, operator token and shared JSONL file, builds both stacks and checks readiness. Existing secrets and log files are preserved. Expected final message: `PASS: Both platforms operational`. Review the script before running it; the execution policy override applies to the child process only.

| Interface | Local URL |
|---|---|
| CoffeeOps console | http://127.0.0.1:5174 |
| Explorer Sentinel | http://127.0.0.1:5173 |
| Simulation Lab | http://127.0.0.1:5173/simulator |
| Grafana | http://127.0.0.1:3000 |
| CoffeeOps readiness | http://127.0.0.1:8001/ready |
| Sentinel health | http://127.0.0.1:8000/api/health |

Copy the operator token to your clipboard locally, then paste it into the CoffeeOps login form:

```powershell
(Get-Content -Raw (Join-Path $env:LOCALAPPDATA 'CoffeeOps\development\operator.token')).Trim() | Set-Clipboard
```

Do not share this token or the real `.env`. Grafana uses the administrator credentials initialized from the local `.env` (existing Grafana volume credentials may differ). A clean environment starts with no historical incidents. Generate real test events using [the demo](docs/DEMO.md), then analyze the relevant UTC interval in the Log Explorer.

To stop both stacks without deleting persistent data:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\STOP.ps1
```

`START.ps1` was executed successfully on the existing Windows environment. Fresh-machine installation and `STOP.ps1` execution were not yet verified at the recorded checkpoint. Do not use `docker compose down -v` to stop a demo you want to preserve.

## Verified results

Recorded during the competition on 4 December 2026; these are development/demo results, not an independent certification.

| Check | Result |
|---|---:|
| End-to-end failure scenarios | 5/5 |
| CoffeeOps API unit tests | 141 passed |
| API statement coverage | 97.24% |
| Real error events represented in incident snapshots | 19 |
| Real incident snapshots | 15 |
| Multi-service incident snapshots | 1 |
| Incident status persistence after API recreation | PASS |
| Idempotent replay of the same log range | PASS |
| Frontend build from Git index | PASS |

The strongest integration proof is a real MQTT outage: `MQTT_DISCONNECTED` → `HTTP_503` → `API_REQUEST_FAILED`, with one request UUID, three error events and two producing services. The engine produced `MQTT_CONNECTIVITY`, HIGH severity, MEDIUM confidence and runbook RB-005. The 14.768 ms event span is not a detection latency or recovery time.

See [recorded evidence](docs/evidence/sentinel-validation.md), [test procedures](docs/TESTING.md) and [demo guide](docs/DEMO.md). Snapshots are not necessarily distinct underlying outages.

## Technology stack

Python 3.12, FastAPI, Pydantic, SQLite, uv, React, TypeScript, Vite, Tailwind CSS, Nginx, Grafana Alloy, Grafana Loki, Grafana, Docker Compose, pytest, Ruff and Oxlint. Sentinel uses React, FastAPI, PostgreSQL, Mosquitto and Node-RED.

## Security and limitations

All published ports in the validated environment bind to loopback. All five CoffeeOps containers run as non-root, drop Linux capabilities and use `no-new-privileges`; API and web containers additionally have read-only root filesystems. This is a local demonstration configuration, not an internet-ready production deployment. See [security and limitations](docs/SECURITY.md).

The RCA engine is deterministic and explains suspected causes; it is not an AI model or a proof of causation. Analysis is operator-triggered, not automatic alerting or remediation. Prometheus and OpenTelemetry are not deployed. The configured Loki retention is seven days; full-duration retention has not been tested. Historical JSONL rotation, recurrent incident grouping and offline frontend reporting remain limitations.

## Repositories and attribution

- [CoffeeOps](https://github.com/drghassen/coffeeops) — observability platform; tested implementation checkpoint `a314203`.
- [Explorer Sentinel integration](https://github.com/drghassen/explorer_sentinel/tree/feat/coffeeops-integration) — instrumented fork; tested checkpoint `06e3d32`.
- [Original Explorer Sentinel](https://github.com/FediDrz/explorer_sentinel) — original main-challenge application by the teammate; the fork preserves its history and attribution.

For the jury: these repositories provide source code and a local deployment path. They do not themselves constitute a public hosted application. Remote demo access and the official submission requirements must be handled separately.
