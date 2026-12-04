# CoffeeOps - Grafana Validation

> Historical checkpoint: this report records the earlier synthetic Grafana validation. Real Explorer Sentinel integration and the public EC2 deployment were validated later; see [Sentinel validation](sentinel-validation.md) and [AWS deployment](../AWS_DEPLOYMENT.md).

## Infrastructure

- Grafana OSS: 13.3.2
- Loki: 3.7.11
- Alloy: v1.22.0
- Deployment: Docker Compose
- Dashboard UID: coffeeops-errors
- Datasource UID: coffeeops-loki

## Deployment Validation

| Test | Result |
|---|---|
| Grafana health check | PASS |
| SQLite database health | PASS |
| Non-root execution | PASS |
| Persistent storage | PASS |
| Read-only provisioning | PASS |
| Datasource provisioning | PASS |
| Dashboard provisioning | PASS |
| Loki and Alloy unchanged | PASS |

## Dashboard Functional Tests

| Test | Result |
|---|---|
| Total Errors | 4 |
| Affected Services | 3 |
| Errors by Service | PASS |
| Top Error Codes | PASS |
| Error Timeline | PASS |
| Error History | PASS |
| Environment Filter | PASS |
| Service Filter | PASS |
| Request ID Filter | PASS |

## Security Controls

- Non-root execution: UID 472
- All Linux capabilities dropped
- No privilege escalation
- Anonymous access disabled
- Public sign-up disabled
- Localhost port binding
- Read-only provisioning mounts
- Credentials excluded from Git

## Limitations

- Application events are synthetic.
- Single-instance deployment.
- No public HTTPS endpoint existed at this checkpoint.
- Request ID dashboard filter uses substring matching.
- Real application integration was pending at this checkpoint.

## Conclusion

Grafana provisioning and functional validation completed
successfully for the tested synthetic scenarios.

Status: PASS
