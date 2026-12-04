# CoffeeOps - Incident Intelligence Engine

## Architecture

The engine follows a modular monolith architecture.

- clients: Loki HTTP integration
- models: strict event validation and normalization
- engine: fingerprinting, correlation, RCA and triage
- repositories: SQLite incident persistence
- services: application orchestration

## Processing Pipeline

1. Fetch a bounded error batch from Loki.
2. Validate structured application events.
3. Generate deterministic error fingerprints.
4. Correlate events by request identity and context.
5. Produce an evidence-based diagnostic.
6. Classify technical severity.
7. Select an operational runbook.
8. Persist incident snapshots in SQLite.

## Design Decisions

- Python 3.12 with uv dependency management.
- Pydantic strict event validation.
- HTTPX for bounded Loki queries.
- SHA-256 deterministic fingerprints.
- Five-minute correlation window.
- Environment and synthetic-event isolation.
- Rule-based, explainable RCA.
- Independent SQLite persistence.
- Parameterized SQL statements.
- Nanosecond timestamps preserved as JSON strings.
- Idempotent replay of identical event groups.

## Incident Lifecycle

- OPEN
- ACKNOWLEDGED
- RESOLVED

Status changes are explicitly initiated by an operator.
Replaying an identical incident preserves its status.

## Quality Gates

- Ruff linting: PASS
- Automated tests: 88 passed
- Global statement coverage: 98 percent
- Application service coverage: 100 percent
- SQLite integrity check: PASS
- Real Loki integration: PASS

## Validated Scenario

Four synthetic events were retrieved from Loki.

The engine produced two incident candidates:

- Database connectivity failure:
  - Three correlated events
  - Three services
  - HIGH technical severity
  - HIGH heuristic RCA confidence
  - Runbook RB-001

- Unknown root cause:
  - One event
  - MEDIUM technical severity
  - LOW heuristic RCA confidence
  - Runbook RB-000

Repeated processing preserved both incident records
and their existing statuses.

## Security

- No credentials in incident snapshots.
- Raw log messages are not duplicated into SQLite.
- Synthetic and real events remain distinguishable.
- Invalid or saturated log batches are rejected.
- No automatic infrastructure remediation.

## Known Limitations

- No Loki pagination.
- No cross-batch correlation.
- No evolving incident merge.
- Transactions are scoped to individual incidents.
- No operator authentication or status audit trail yet.
- RCA confidence is heuristic, not statistical.
- Technical severity does not establish business impact.
- Application integration remains to be validated.

## Next Phase

Expose the application service through FastAPI
and implement the CoffeeOps administrative console.
