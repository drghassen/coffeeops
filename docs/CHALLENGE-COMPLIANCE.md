# Nuit de l'Info 2026 challenge compliance

Challenge: “Un café, deux sucres, trois erreurs dans les logs”

Assessment date: 4 December 2026

Scope: CoffeeOps documentation, recorded local evidence and verified AWS EC2 deployment

This matrix maps the official deliverables to source code, operator documentation and visual evidence. `Validated locally` refers to the recorded Windows/Docker Desktop environment. `Validated on AWS` refers to the deployed single-instance EC2 demonstration. Neither status means independent certification, production readiness or official jury acceptance.

## Official requirement matrix

| Official requirement | Implemented capability | Source files | Documentation | Visual evidence | Status | Limitation or remaining action |
|---|---|---|---|---|---|---|
| Repository URL for the auxiliary project | CoffeeOps observability and incident-intelligence platform | [CoffeeOps repository](https://github.com/drghassen/coffeeops) | [Main README](../README.md) | [CoffeeOps overview](evidence/screenshots/09-coffeeops-overview.png) | **Available** | Repository availability is separate from public application hosting. |
| Installation, configuration and usage documentation for consulting errors | Adjacent-clone deployment; `START.ps1`; Compose validation; local and EC2 access; Log Explorer, Grafana and demo workflow | `START.ps1`; `STOP.ps1`; `compose*.yaml`; `observability/alloy/config.alloy`; `observability/loki/loki-config.yaml` | [Quick start](../README.md#quick-start-windows); [AWS deployment](AWS_DEPLOYMENT.md); [integration deployment](../integrations/explorer-sentinel/README.md#deployment); [demo guide](DEMO.md); [testing](TESTING.md); [security](SECURITY.md) | [Alloy pipeline](evidence/screenshots/05-alloy-pipeline.png); [Log Explorer](evidence/screenshots/12-coffeeops-log-explorer.png); [Grafana history](evidence/screenshots/08-grafana-error-history.png) | **Validated locally and on AWS** | Fresh-machine startup and `STOP.ps1` execution were not recorded as verified. AWS is a single-instance demonstration. |
| Repository URL for the main application | Original Explorer Sentinel plus the instrumented integration fork | [Original application](https://github.com/FediDrz/explorer_sentinel); [instrumented fork](https://github.com/drghassen/explorer_sentinel/tree/feat/coffeeops-integration); [validated commit](https://github.com/drghassen/explorer_sentinel/tree/06e3d32da428fdcd86554e43364f470d499bbdfb) | [integration documentation](../integrations/explorer-sentinel/README.md) | [Sentinel simulator](evidence/screenshots/01-sentinel-simulator.png) | **Available** | Validation applies to the full SHA shown above, not future branch changes. The upstream repository was not modified. |
| Precise main-application configuration and instrumentation document | Browser reporting, request-ID propagation, HTTP middleware, PostgreSQL/MQTT observation, telemetry validation, JSONL writer and shared bind mount | `backend/coffeeops_logging.py`; `backend/main.py`; `frontend/src/telemetry.js`; `frontend/src/main.jsx`; `compose.coffeeops.yaml` at Sentinel SHA `06e3d32…` | [Verified source-line inventory](../integrations/explorer-sentinel/README.md#verified-source-line-inventory) | [Browser reporting](evidence/screenshots/04-browser-error-reporting.png); [correlated Loki records](evidence/screenshots/06-loki-correlated-errors.png) | **Validated** | PostgreSQL, Mosquitto and Node-RED failures are observed by Sentinel; their native log streams are not collected. |
| Exact file paths, line numbers and role in recording/transmission | Twelve immutable source ranges cover every integration component requested by the challenge | Sentinel files and ranges linked to full SHA `06e3d32da428fdcd86554e43364f470d499bbdfb` | [Source-line table](../integrations/explorer-sentinel/README.md#verified-source-line-inventory) | [Global architecture](diagrams/01-global-system-architecture.png) | **Verified against Git** | Line numbers are valid for the pinned commit only. JSON uses `service`; Alloy derives Loki label `service_name`. |
| Demonstration URL and required credentials | Public CoffeeOps, Grafana and Explorer Sentinel HTTPS URLs; separate local/AWS credentials; owner-authorized public application credentials | `START.ps1`; `.env.example`; `compose.override.yaml`; `compose.api.yaml`; `compose.web.yaml` | [Live demo](../README.md#live-demo); [public jury access](LOGIN.md); [AWS deployment](AWS_DEPLOYMENT.md); [security boundaries](SECURITY.md) | [Docker runtime](evidence/screenshots/15-docker-runtime.png) | **Validated for AWS jury access** | HTTPS and the three application authentication boundaries passed. Exhaustive interactive browser acceptance was not run. Credentials are temporary and must be rotated after evaluation. |

## Validated engineering results

| Result | Recorded outcome | Evidence |
|---|---:|---|
| Controlled end-to-end scenarios | 5/5 passed | [Testing](TESTING.md#recorded-test-results) |
| CoffeeOps API unit tests | 141 passed | [Testing](TESTING.md#unit-tests-and-lint) |
| API statement coverage | 97.24% (689 statements, 19 missed) | [Testing](TESTING.md#unit-tests-and-lint) |
| Cross-service MQTT incident | 3 correlated events, 2 producing services | [Sentinel validation](evidence/sentinel-validation.md#cross-service-chain-t05) |
| Observed event interval | 14.768 ms | [Sentinel validation](evidence/sentinel-validation.md#cross-service-chain-t05) |
| Diagnosis | `MQTT_CONNECTIVITY`; HIGH severity; MEDIUM confidence; RB-005 | [Incident screenshot](evidence/screenshots/10-coffeeops-incident-rca.png) |
| Incident state behavior | Lifecycle, SQLite persistence and exact-replay idempotence passed | [Testing](TESTING.md#persistence-and-replay-checks) |
| AWS historical import | 20 real events ingested; 16 incidents reconstructed; 2 producer services; 1 multi-service incident | [AWS deployment](AWS_DEPLOYMENT.md#historical-data-import-and-reconstruction) |
| AWS runtime checkpoint | 10 containers; zero unexpected restarts; zero OOM kills | [AWS testing](TESTING.md#aws-ec2-deployment-validation) |
| AWS public access | CoffeeOps, Grafana and Sentinel HTTPS/authentication checks with certificate verification | [AWS deployment](AWS_DEPLOYMENT.md#deployment-verification) |

The 14.768 ms measurement is the interval between the first and last correlated events. It is not a detection time, ingestion latency, outage duration or MTTR.

## Evidence-counter interpretation

- Initial validated checkpoint: 19 unique real events, 15 real incident snapshots, two producing services and one multi-service snapshot.
- Later visual checkpoint: 24 received and accepted records, 20 matching real events, zero rejected, 18 snapshots processed across all scopes and 16 matching real snapshots in the Incident Explorer.
- Grafana's 24-error overview includes four older synthetic TaskFlow records. Its five service labels are therefore not five real Sentinel producers.
- AWS import checkpoint: 20 real events, zero synthetic events and 16 reconstructed incidents. A fresh SQLite database set all reconstructed incidents to `OPEN`; local lifecycle statuses were not migrated.
- Incident snapshots are deterministic analyses of exact event sets and are not necessarily distinct underlying outages.

See the [15-image evidence index](evidence/screenshots/README.md) for original captions and counter context.

## Validation boundaries

The following are not validated or claimed:

- official submission acceptance;
- fresh-machine installation and recorded `STOP.ps1` execution;
- full-duration seven-day retention, production load, high availability or backup/restore;
- Certbot renewal dry-run and long-term certificate renewal behavior;
- final SSH host inspection, blocked until an authorized operator unlocks the passphrase-protected key;
- exhaustive interactive browser acceptance testing;
- native PostgreSQL, Mosquitto or Node-RED log ingestion;
- automatic detection, alerting, remediation or causal proof from the RCA engine;
- exhaustive security or vulnerability certification.

Remote evaluation uses HTTPS endpoints, restricted SSH and the owner-authorized temporary credentials in [the public access guide](LOGIN.md). Loki, Alloy, PostgreSQL, Mosquitto, Node-RED and internal APIs remain non-public. Explorer Sentinel's browser interface is exposed on HTTPS 8443 with HTTP Basic Authentication. Public access must be revoked or restricted and credentials rotated after evaluation. The public IPv4 may change after an EC2 stop/start operation.
