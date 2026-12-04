# CoffeeOps - End-to-End Logging Validation

> Historical checkpoint: this report records the earlier synthetic logging validation. Real Explorer Sentinel integration and the public EC2 deployment were validated later; see [Sentinel validation](sentinel-validation.md) and [AWS deployment](../AWS_DEPLOYMENT.md).

## Test Date

2026-12-04 (UTC+01:00)

## Infrastructure

- Grafana Loki: 3.7.11
- Grafana Alloy: v1.22.0
- Deployment: Docker Compose
- Collection: JSON Lines
- Storage: Persistent Docker volumes
- Network: coffeeops_observability

## Security Controls

- Non-root execution
- All Linux capabilities dropped
- No privilege escalation
- Read-only Alloy configuration and log sources
- No Docker socket access
- Management endpoints bound to localhost

## End-to-End Results

| Test | Result |
|---|---|
| Infrastructure readiness | PASS |
| Automatic file discovery | PASS |
| Log ingestion | 3/3 |
| JSON integrity | PASS |
| Label extraction | PASS |
| Timestamp preservation | PASS |
| Request correlation | PASS |
| Visible duplicates | 0 |
| Observed ingestion latency | 4164 ms |

## Correlation Test

Request ID:
ba6f7d96-dee7-43c2-905d-01d639ef6807

Services:

- taskflow-postgres: DB_CONNECTION_FAILED
- taskflow-backend: HTTP_503
- taskflow-frontend: API_REQUEST_FAILED

Synthetic event timeline: 200 ms.

## Resilience Test

Request ID:
49195e3f-f805-4681-8122-01c6552ca101

| Test | Result |
|---|---|
| Controlled Alloy shutdown | PASS |
| Event written during downtime | PASS |
| Alloy container recreation | PASS |
| Loki container unchanged | PASS |
| Historical events preserved | 3/3 |
| New event recovered | 1/1 |
| Recovered event integrity | PASS |
| Visible duplicates | 0 |
| Previous file offset | 924 bytes |
| Final file offset | 1239 bytes |
| Lines read after recreation | 1 |

## Limitations

- All application events were synthetic.
- The ingestion latency is a single observation.
- The recovery polling duration is not an RTO.
- Crash recovery and exactly-once delivery are not proven.
- Seven-day Loki retention is configured but not tested.
- Real application integration was pending at this checkpoint.

## Conclusion

The CoffeeOps logging data plane passed the
functional and controlled resilience tests.

Status: PASS for the tested scenarios.
