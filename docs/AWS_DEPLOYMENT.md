# AWS EC2 deployment

## Deployment status

CoffeeOps and the instrumented Explorer Sentinel application are deployed on a single AWS EC2 instance in `eu-west-1`. Public HTTPS connectivity and the two public health endpoints were verified from an external Windows workstation with normal TLS certificate validation enabled.

| Public interface | URL | Authentication |
|---|---|---|
| CoffeeOps | [https://108.130.15.69/](https://108.130.15.69/) | CoffeeOps operator token |
| Grafana | [https://108.130.15.69/grafana/](https://108.130.15.69/grafana/) | Grafana administrator account |
| Explorer Sentinel | [https://108.130.15.69:8443/](https://108.130.15.69:8443/) | HTTP Basic Authentication |

The owner-authorized application credentials are published in the [jury access guide](LOGIN.md) for temporary demonstration use. Local and AWS credentials are independent. AWS IAM credentials, access keys, SSH private keys and TLS private keys are not published.

## Compute baseline

| Property | Deployed value |
|---|---|
| AWS region | `eu-west-1` |
| EC2 instance type | `m7i-flex.large` |
| Operating system | Ubuntu 24.04 LTS |
| Architecture | `x86_64` |
| Compute | 2 vCPU |
| Memory | 8 GiB |
| Root storage | 30 GiB gp3 |
| Public IPv4 | `108.130.15.69` |
| Docker Engine | 29.10.1 |
| Docker Compose | 5.8.1 |
| Nginx | 1.24.0 |
| Certbot | 5.10.0 |

## Edge architecture

```mermaid
flowchart LR
    I[Internet client] -->|HTTPS 443| SG[AWS Security Group]
    SG --> N[Nginx TLS reverse proxy]
    SG -->|HTTPS 8443| S[Explorer Sentinel UI\nHTTP Basic Authentication]
    N -->|/| W[CoffeeOps Web\n127.0.0.1:5174]
    N -->|/grafana/| G[Grafana\n127.0.0.1:3000]
    W --> A[CoffeeOps API]
    G --> L[Grafana Loki]
    A --> L
```

The public application entry points are the Nginx routes on HTTPS 443 and the Basic-authenticated Explorer Sentinel endpoint on HTTPS 8443. Nginx terminates TLS for the documented CoffeeOps and Grafana routes and proxies:

- `/` to CoffeeOps Web on `127.0.0.1:5174`;
- `/grafana/` to Grafana on `127.0.0.1:3000`.

CoffeeOps API, Loki, Alloy, Sentinel API, PostgreSQL, Mosquitto and Node-RED are not directly reachable from the Internet. Sentinel's browser interface is available only through the documented HTTPS 8443 endpoint and HTTP Basic Authentication. The application and observability flow behind this edge remains the same as the local architecture:

![CoffeeOps and Explorer Sentinel application architecture.](diagrams/01-global-system-architecture.png)

*Figure 1 — Application instrumentation, JSONL collection, Loki storage and CoffeeOps incident analysis behind the EC2 HTTPS edge. [Open the editable SVG](diagrams/01-global-system-architecture.svg).*

## Network controls

The verified Security Group inbound policy is:

| Protocol and port | Source | Purpose |
|---|---|---|
| TCP 22 | Administrator public IPv4 restricted to `/32` | SSH administration |
| TCP 80 | Public | ACME HTTP-01 validation and redirect to HTTPS |
| TCP 443 | Public | CoffeeOps and Grafana HTTPS access |
| TCP 8443 | Public | Explorer Sentinel HTTPS access protected by HTTP Basic Authentication |

No application container port is opened directly by the Security Group. Port 80 is not an application clear-text endpoint; Nginx uses it for ACME validation and HTTPS redirection.

## Container inventory

Ten containers were running at the initial deployment validation.

| Stack | Containers |
|---|---|
| CoffeeOps | CoffeeOps Web, CoffeeOps API, Grafana, Loki, Alloy |
| Explorer Sentinel | Sentinel Web, Sentinel API, PostgreSQL, Mosquitto MQTT, Node-RED |

At that checkpoint, all ten containers were running, with zero unexpected restarts and zero OOM-killed containers. This is a point-in-time validation, not an availability or capacity guarantee.

## Authentication and secret separation

- CoffeeOps API access uses the operator token supplied to the API container through `COFFEEOPS_TOKEN_FILE` and the Compose secret `COFFEEOPS_API_TOKEN`.
- Grafana uses its own administrator username and password.
- Explorer Sentinel uses HTTP Basic Authentication on the public port 8443 endpoint.
- The AWS operator token and Grafana password differ from the local demonstration credentials.
- Token separation was verified using SHA-256 fingerprints.
- The project owner authorized publication of the temporary application credentials in `docs/LOGIN.md` for jury evaluation.
- This authorization does not extend to AWS IAM credentials, AWS access keys, SSH private keys or TLS private keys.

See [login and credential handling](LOGIN.md) for the environment-specific access procedure.

## TLS configuration

Nginx terminates TLS using a Let's Encrypt certificate issued directly for the public IPv4 address. The deployed endpoint supports TLS 1.2 and TLS 1.3.

| Control | Status |
|---|---|
| Public IPv4 certificate | Installed |
| Nginx TLS termination | Validated |
| External certificate verification | Validated from Windows |
| Certbot automatic renewal timer | Enabled |
| Nginx certificate reload deploy hook | Installed |
| Initial certificate expiration | 10 December 2026 |
| Certbot renewal dry-run | **Pending validation** |

The deploy hook reloads Nginx after a successful renewal. Renewal behavior must not be considered validated until `certbot renew --dry-run` completes successfully and the timer/hook result is reviewed.

The public IPv4 address may change after an EC2 stop/start operation. If it changes, the published URLs, Nginx routing and IP-address certificate must be reassessed before reopening the demo.

## Historical data import and reconstruction

The EC2 deployment imported 20 real historical error events. All 20 were ingested into Loki and reconstructed into 16 CoffeeOps incident snapshots.

| Result | Verified value |
|---|---:|
| Imported real error events | 20 |
| Events ingested into Loki | 20 |
| Reconstructed incidents | 16 |
| Affected producer services | 2 |
| Multi-service incidents | 1 |
| HIGH severity incidents | 13 |
| MEDIUM severity incidents | 3 |
| Synthetic events in imported dataset | 0 |

The SQLite incident database was created fresh. Historical incident lifecycle states were not migrated, so all 16 reconstructed incidents initially have `OPEN` status. This differs from the local evidence checkpoint where an incident had been manually acknowledged and resolved; the error evidence was imported, not the prior SQLite lifecycle state.

## Deployment verification

| Check | Result |
|---|---|
| CoffeeOps readiness | HTTP 200 |
| Loki readiness | HTTP 200 |
| Grafana database | OK |
| Sentinel API health | OK |
| Sentinel MQTT connectivity | `true` |
| Web-to-API authenticated communication | Validated |
| Public HTTPS connectivity | Validated |
| External TLS verification | Validated |
| CoffeeOps operator-token authentication | Validated |
| Grafana administrator authentication | Validated |
| Sentinel HTTP Basic Authentication | Validated |
| Sentinel unauthenticated HTTPS boundary | HTTP 401 (expected) |
| Running containers | 10 |
| Unexpected restarts at initial validation | 0 |
| OOM-killed containers at initial validation | 0 |

These checks validate initial deployment functionality. The public HTTPS endpoints and all three documented application authentication boundaries were rechecked with certificate verification enabled; Sentinel rejected unauthenticated and invalid credentials with HTTP 401. An exhaustive interactive browser walkthrough was not run during the final release pass. No long-term availability, load capacity, disaster recovery or production readiness is established.

## Operational verification commands

The following read-only commands can be used on the EC2 host without printing application secrets:

```bash
sudo nginx -t
sudo systemctl status nginx --no-pager
sudo systemctl status certbot.timer --no-pager
sudo certbot certificates

docker ps --format 'table {{.Names}}\t{{.Status}}\t{{.Ports}}'
docker inspect --format '{{.Name}} restart={{.RestartCount}} oom={{.State.OOMKilled}}' $(docker ps -q)

curl --fail --silent --show-error http://127.0.0.1:5174/healthz
curl --fail --silent --show-error http://127.0.0.1:3000/api/health
curl --fail --silent --show-error http://127.0.0.1:3100/ready
curl --fail --silent --show-error http://127.0.0.1:8001/ready
curl --fail --silent --show-error http://127.0.0.1:8000/api/health
```

External Windows verification uses the default certificate validation behavior; do not disable certificate checks:

```powershell
Invoke-WebRequest 'https://108.130.15.69/healthz'
Invoke-RestMethod 'https://108.130.15.69/grafana/api/health'
```

After an approved Nginx configuration or certificate change:

```bash
sudo nginx -t
sudo systemctl reload nginx
```

The renewal dry-run remains a pending task. Final host-side verification was blocked because the available SSH private key requires an interactive passphrase and was not unlocked for this audit. When host access is restored, validate renewal with `sudo certbot renew --dry-run`, then review the timer and deploy-hook behavior. This document does not claim that command has succeeded.

## Limitations and remaining work

- The deployment is one EC2 instance in one Availability Zone; there is no load balancer, failover node or high-availability claim.
- Persistent data shares the instance lifecycle. Backup/restore and disaster-recovery procedures have not been validated.
- The 30 GiB gp3 volume has not been load- or capacity-tested for production workloads.
- Full-duration Loki retention remains unverified.
- Certbot renewal dry-run is pending.
- Final SSH host inspection is blocked until the passphrase-protected private key is unlocked by an authorized operator.
- Exhaustive interactive browser acceptance testing was not run during the final release pass; protocol-level HTTPS and authentication checks passed.
- The public IPv4 can change after stop/start; no stable-address guarantee is documented.
- Historical incident statuses were not migrated to EC2.
- Public demonstration access must be revoked or restricted and all published AWS application credentials rotated after jury evaluation.
- The public Grafana administrator account and Sentinel password `1234` create elevated unauthorized-access and brute-force risk while the demo remains reachable.
- Initial zero-restart and zero-OOM results are point-in-time observations, not an uptime guarantee.
