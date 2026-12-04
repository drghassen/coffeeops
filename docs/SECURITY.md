# Security posture and limitations

## Verified runtime controls

The local runtime inspection showed all five CoffeeOps containers running non-root, non-privileged, with `cap_drop: ALL` and `no-new-privileges:true`. The API and web use read-only root filesystems, writable tmpfs where needed, memory limits of 512 MiB and 128 MiB respectively, and persistent SQLite storage for the API. Alloy, Loki and Grafana have writable root filesystems. All five reported zero restarts and no OOM kill at the inspection point. All published ports on both stacks bind to 127.0.0.1; PostgreSQL and MQTT are not published to the host.

- Operator authentication uses a local randomly generated token file mounted as a Compose secret. The UI keeps the token in memory. There is no multi-user RBAC.
- Nginx proxies API requests on the same origin and applies browser security headers. Grafana requires authentication, disables anonymous access and sign-up.
- `.env`, token files, raw logs, SQLite data, local virtual environments and frontend dependencies/build outputs must not be committed. The operator token lives outside the repository in `%LOCALAPPDATA%\CoffeeOps\development\operator.token`.
- The Sentinel instrumentation emits predefined sanitized messages instead of raw exception details or browser payloads. The client reporting endpoint validates the schema, limits request size and applies a process-local rate limit.
- CoffeeOps application base images are digest-pinned and dependencies use `uv.lock` and `package-lock.json`. Other stack images use version tags, including moving tags in Sentinel. This is not a complete supply-chain attestation.

## AWS EC2 perimeter and TLS

The public challenge deployment adds an AWS Security Group and HTTPS ingress boundary in front of the loopback-bound application ports. CoffeeOps and Grafana use the Nginx reverse proxy on 443; the Explorer Sentinel jury interface is exposed separately on HTTPS 8443 with HTTP Basic Authentication.

| Inbound port | Exposure | Purpose |
|---|---|---|
| TCP 22 | Administrator IPv4 restricted to `/32` | SSH administration |
| TCP 80 | Public | ACME HTTP-01 validation and redirect to HTTPS |
| TCP 443 | Public | CoffeeOps and Grafana HTTPS access |
| TCP 8443 | Public | Explorer Sentinel HTTPS access protected by HTTP Basic Authentication |

Nginx terminates TLS and routes `/` to CoffeeOps Web at `127.0.0.1:5174` and `/grafana/` to Grafana at `127.0.0.1:3000`. Explorer Sentinel's browser UI is reachable through port 8443; Sentinel API, PostgreSQL, Mosquitto and Node-RED remain non-public. CoffeeOps API, Loki and Alloy are also inaccessible directly from the Internet.

The deployed Let's Encrypt certificate is issued for the public IPv4 address and supports TLS 1.2 and TLS 1.3. External certificate verification passed. The initial certificate expires on 10 December 2026. The Certbot renewal timer and Nginx reload deploy hook are installed, but the renewal dry-run is still pending; renewal success is not claimed.

AWS and local demonstration credentials are independent. Token separation was checked using SHA-256 fingerprints. The project owner explicitly authorized the temporary application credentials in [the public jury access guide](LOGIN.md). That authorization does not include AWS IAM credentials, access keys, SSH private keys, TLS private keys or any other infrastructure secret.

Public credentials materially increase risk. The CoffeeOps token permits operational access and incident-status changes. The published Grafana `admin` account has administrative privileges. Sentinel's password `1234` is weak and susceptible to guessing and automated brute-force attempts; HTTP Basic Authentication also reuses the credential on each request and depends on TLS for confidentiality in transit.

## Boundaries and residual risks

| Risk or limitation | Current behavior |
|---|---|
| Public internet exposure | The local configuration remains loopback-only. The AWS demo exposes CoffeeOps/Grafana through 443 and the Basic-authenticated Sentinel UI through 8443. Internal APIs, Loki, PostgreSQL, MQTT and Node-RED remain non-public. |
| Authentication | Single CoffeeOps operator token and a separate Grafana account; no user identities, RBAC, session revocation or incident audit trail. |
| Credentials | Local and AWS application credentials are separate but intentionally public for the temporary jury demo. Infrastructure credentials remain private. |
| Public administrator access | The published Grafana `admin` account can perform privileged changes; compromise impact is higher than read-only dashboard access. |
| Weak Sentinel password | `1234` provides little resistance to guessing or automated attacks. Public 8443 access must be removed or restricted after evaluation. |
| Logging reliability | Frontend reporting and file writes are best effort. A 204 response is not durable delivery confirmation. No offline reporting queue. |
| Log lifecycle | Loki retention configured for seven days, not verified over that full duration. Shared JSONL file has no implemented rotation; Docker stdout log rotation is separate. |
| Query completeness | Bounded query size/range, no pagination. Refresh fails closed for incomplete/invalid batches. |
| Incident semantics | Rule-based hypotheses, manual status changes; no automatic remediation or full recurrent-outage deduplication. |
| Availability | Local and AWS deployments are single-node. The EC2 demo has no load balancer, failover instance, backup/restore drill or production load test. |
| TLS lifecycle | Certificate validation passed, but Certbot renewal dry-run remains pending. The public IPv4 may change after EC2 stop/start. |
| Application security | Sentinel demo credentials, trust model and broader security posture need review before production use. |
| Vulnerabilities | Runtime hardening and targeted Git checks performed; no claim of zero CVEs or exhaustive historical secret scanning. |

The EC2 demo uses HTTPS and restricted SSH. Do not broaden the Security Group to expose Loki, Alloy, PostgreSQL, Mosquitto, Node-RED or internal API ports. After jury evaluation, remove or restrict public application access, close port 8443 if it is no longer required, rotate the CoffeeOps token and Grafana password, and replace or remove the Sentinel Basic Authentication account. Apart from the explicitly authorized values in `docs/LOGIN.md`, never publish application or infrastructure secrets in screenshots, logs, issues or submission text. See [AWS deployment](AWS_DEPLOYMENT.md) for the complete boundary and operational limitations.
