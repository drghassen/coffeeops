# Explorer Sentinel integration

The main-challenge application is [Explorer Sentinel](https://github.com/FediDrz/explorer_sentinel). CoffeeOps uses an [instrumented fork](https://github.com/drghassen/explorer_sentinel/tree/feat/coffeeops-integration), validated at commit `06e3d32da428fdcd86554e43364f470d499bbdfb`. No changes to the upstream repository are required for this deployment.

## Integration contract

The initial generic logging contract is preserved at [logging-contract.md](../taskflow/logging-contract.md). This integration uses UTC structured JSONL records with `service_name`, `environment`, `level`, `event`, `message`, `error_code` and `synthetic`; request UUID, dependency, HTTP status and exception type are included when applicable. The timestamp field is `timestamp`. The integration emits `environment=demo` and `synthetic=false` for its actual error events. Raw exception text and arbitrary frontend error messages are not ingested.

| Instrumentation | Purpose |
|---|---|
| `backend/coffeeops_logging.py` | Structured JSONL writer and request context |
| `backend/main.py` | HTTP middleware, database/MQTT/telemetry error handling, client-error endpoint |
| `frontend/src/telemetry.js` | Request UUID generation and sanitized frontend reporting |
| `frontend/src/main.jsx` | Scenario/action request instrumentation and runtime error handling |
| `compose.coffeeops.yaml` | Shared JSONL bind mount |

Sentinel writes backend and frontend-attributed events to a single file. PostgreSQL and MQTT are dependencies, not independently collected log producers. Browser error reporting is best effort and the local reporting endpoint is not an authenticated production telemetry gateway.

## Deployment

Use two adjacent clones named `coffeeops` and `explorer_sentinel`; run CoffeeOps `START.ps1`. The overlay references `../coffeeops/data/logs/sentinel-backend.jsonl`, so the file must exist before the Sentinel API starts. The startup script creates it without truncating existing content. Alloy reads the directory read-only. The two stacks remain on separate Docker networks.

See the [main README](../../README.md), [demo](../../docs/DEMO.md) and [recorded evidence](../../docs/evidence/sentinel-validation.md). For integration changes, coordinate with the original application owner; do not overwrite the upstream repository or its main branch.
