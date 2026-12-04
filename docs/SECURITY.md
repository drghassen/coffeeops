# Security posture and limitations

## Verified runtime controls

The local runtime inspection showed all five CoffeeOps containers running non-root, non-privileged, with `cap_drop: ALL` and `no-new-privileges:true`. The API and web use read-only root filesystems, writable tmpfs where needed, memory limits of 512 MiB and 128 MiB respectively, and persistent SQLite storage for the API. Alloy, Loki and Grafana have writable root filesystems. All five reported zero restarts and no OOM kill at the inspection point. All published ports on both stacks bind to 127.0.0.1; PostgreSQL and MQTT are not published to the host.

- Operator authentication uses a local randomly generated token file mounted as a Compose secret. The UI keeps the token in memory. There is no multi-user RBAC.
- Nginx proxies API requests on the same origin and applies browser security headers. Grafana requires authentication, disables anonymous access and sign-up.
- `.env`, token files, raw logs, SQLite data, local virtual environments and frontend dependencies/build outputs must not be committed. The operator token lives outside the repository in `%LOCALAPPDATA%\CoffeeOps\development\operator.token`.
- The Sentinel instrumentation emits predefined sanitized messages instead of raw exception details or browser payloads. The client reporting endpoint validates the schema, limits request size and applies a process-local rate limit.
- CoffeeOps application base images are digest-pinned and dependencies use `uv.lock` and `package-lock.json`. Other stack images use version tags, including moving tags in Sentinel. This is not a complete supply-chain attestation.

## Boundaries and residual risks

| Risk or limitation | Current behavior |
|---|---|
| Public internet exposure | Not supported by this local configuration. Loki is unauthenticated; Sentinel's demo API and browser reporting endpoint are not authenticated. |
| Authentication | Single operator token, no user identities, RBAC, session revocation or incident audit trail. |
| Secrets | Grafana credentials are held in local `.env`; local machine access and filesystem permissions matter. |
| Logging reliability | Frontend reporting and file writes are best effort. A 204 response is not durable delivery confirmation. No offline reporting queue. |
| Log lifecycle | Loki retention configured for seven days, not verified over that full duration. Shared JSONL file has no implemented rotation; Docker stdout log rotation is separate. |
| Query completeness | Bounded query size/range, no pagination. Refresh fails closed for incomplete/invalid batches. |
| Incident semantics | Rule-based hypotheses, manual status changes; no automatic remediation or full recurrent-outage deduplication. |
| Availability | Local single-node deployment; no HA, backup/restore drill or production load test. |
| Application security | Sentinel demo credentials, trust model and broader security posture need review before production use. |
| Vulnerabilities | Runtime hardening and targeted Git checks performed; no claim of zero CVEs or exhaustive historical secret scanning. |

For remote evaluation, use an approved controlled access mechanism with HTTPS, strong authentication and restricted network access. Do not expose Loki, Alloy, PostgreSQL, Mosquitto or internal API ports. Review Sentinel's security before exposing its UI/API. Never include operator tokens, passwords or sensitive data in screenshots, logs or submission text.
