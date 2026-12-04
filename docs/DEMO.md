# Jury demonstration — real MQTT incident

Target: demonstrate historical error recording and cross-service diagnostics on the main-challenge application. Use a local isolated demo or the public jury environment. Keep the required browser tabs open. Only the owner-authorized temporary application credentials in `docs/LOGIN.md` may be shared; never expose AWS IAM, SSH or TLS private credentials. A fresh deployment has no historical incidents until test events are generated and analyzed.

For the public jury walkthrough, use [CoffeeOps](https://108.130.15.69/), [Grafana](https://108.130.15.69/grafana/), [Explorer Sentinel](https://108.130.15.69:8443/) and the [published jury authentication guide](LOGIN.md). The EC2 dataset contains 20 imported real events and 16 reconstructed incidents. Because the AWS SQLite database was created fresh, all reconstructed incidents initially show `OPEN`; local lifecycle statuses were not migrated. Do not run the controlled outage below against the public instance without explicit operator coordination.

![Real MQTT failure investigation from trigger through resolution.](diagrams/03-real-mqtt-failure-investigation.png)

*Figure 1 — Validated three-event request chain, historical collection, deterministic diagnosis and manual recovery. [Open the editable SVG](diagrams/03-real-mqtt-failure-investigation.svg). The 14.768 ms value is the observed event span, not detection or recovery latency.*

## 1. Healthy baseline

Start both stacks with `START.ps1`. Open [Simulation Lab](http://127.0.0.1:5173/simulator) and [CoffeeOps](http://127.0.0.1:5174). Authenticate locally. In Simulation Lab open DevTools Network (Fetch/XHR), click **Normal expedition**, confirm HTTP 200 and fresh telemetry. In CoffeeOps use the `real` scope.

## 2. Controlled outage

From the CoffeeOps directory in PowerShell:

```powershell
$coffeeops = (Get-Location).Path
$sentinel = Join-Path (Split-Path $coffeeops -Parent) 'explorer_sentinel'
$sc = @('-f', "$sentinel/compose.yaml", '-f', "$sentinel/compose.coffeeops.yaml")
$start = [DateTimeOffset]::UtcNow
docker compose @sc stop mqtt
Start-Sleep -Seconds 3
Invoke-RestMethod http://127.0.0.1:8000/api/health
```

Expected `mqtt=False`. In the existing browser tab click **Normal expedition** again. Network should show `scenario` HTTP 503 and `client-errors` HTTP 204. Do not reload the page unnecessarily; the service worker may serve cached assets. Capture the Network panel if needed.

**Restore the broker immediately even if the browser test fails:**

```powershell
docker compose @sc start mqtt
Start-Sleep -Seconds 6
$end = [DateTimeOffset]::UtcNow
Invoke-RestMethod http://127.0.0.1:8000/api/health
$start.ToString('o')
$end.ToString('o')
```

If MQTT is not yet connected, repeat the health check until connected or troubleshoot before continuing. Confirm successful scenario submission and fresh telemetry in the browser.

## 3. Historical logs and RCA

In CoffeeOps Log Explorer, select the UTC interval covering `$start` to `$end`, environment `demo`, scope `real`. Search, then analyze all errors in the selected interval. Show timestamp, source service, error code, diagnostic message and shared request ID. Select the incident containing two services and three events.

Expected chain: `MQTT_DISCONNECTED` (backend) → `HTTP_503` (backend) → `API_REQUEST_FAILED` (frontend). An independent disconnect callback may also be present. Expected RCA: `MQTT_CONNECTIVITY`, suspected component `sentinel-mqtt`, HIGH severity, MEDIUM confidence, runbook RB-005.

Optional independent API verification:

```powershell
$headers = @{ Authorization = 'Bearer ' + (Get-Content -Raw (Join-Path $env:LOCALAPPDATA 'CoffeeOps\development\operator.token')).Trim() }
$range = @{
    start_ns = ($start.ToUnixTimeMilliseconds() * 1000000L).ToString()
    end_ns = ($end.ToUnixTimeMilliseconds() * 1000000L).ToString()
    limit = 1000
}
$query = $range.Clone()
$query.scope = 'real'
$query.environment = 'demo'
$logs = Invoke-RestMethod -Method Post -Uri 'http://127.0.0.1:5174/api/v1/logs/search' -Headers $headers -ContentType 'application/json' -Body ($query | ConvertTo-Json)
$logs | Select-Object received, accepted, rejected, matched, partial
$logs.logs | Format-Table timestamp, service, error_code, request_id -AutoSize
```

Never print `$headers` or record the token in a video.

![CoffeeOps Historical Log Explorer after the wider query.](evidence/screenshots/12-coffeeops-log-explorer.png)

*Figure 2 — Later wider query: 24 records received and accepted, 20 matching real events, zero rejected and 18 snapshots processed across all scopes.*

![Structured PostgreSQL failure records in CoffeeOps.](evidence/screenshots/13-coffeeops-structured-logs.png)

*Figure 3 — Historical records expose UTC time, producing service, error code, sanitized diagnostic message and dependency.*

## 4. Close the incident

Select ACKNOWLEDGED in the incident detail status menu. Once recovery is confirmed, select RESOLVED. Show the runbook and the updated dashboard. Explain that status updates persist in SQLite and that replay of the same exact event set does not duplicate the incident. These properties were tested by recreating the API container during the competition.

![RB-005 investigation, remediation and recovery guidance.](evidence/screenshots/11-coffeeops-runbook.png)

*Figure 4 — The selected runbook guides the operator; it does not execute remediation.*

![Resolved correlated MQTT incident after the wider analysis.](evidence/screenshots/14-coffeeops-resolved.png)

*Figure 5 — Later checkpoint: 16 matching real snapshots among 18 loaded snapshots, with the correlated MQTT incident still resolved.*

## 5. Suggested narration

"CoffeeOps records errors across application layers and makes their historical context searchable. We stop the actual MQTT dependency, observe a failed request and its frontend impact, and correlate three events using one request identifier. The deterministic engine identifies the suspected MQTT connectivity failure and proposes a runbook. After recovery, the operator resolves the incident. This is evidence-driven diagnosis, not automatic repair."
