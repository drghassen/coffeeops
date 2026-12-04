# CoffeeOps — Visual evidence

These are original screenshots from the local Windows/Docker Desktop demonstration on 4 December 2026. They document controlled technical failure tests in Explorer Sentinel and CoffeeOps. They are not screenshots of a publicly hosted production deployment.

## Recommended jury walkthrough

Start with the application context, show the browser HTTP failure and error reporting, then follow Alloy, Loki, Grafana and the CoffeeOps console through diagnosis, runbook and manual resolution.

The shared request ID for the MQTT incident is `80f3e346-26c9-477f-9be6-2a5ed091f7a7`. The three events are `MQTT_DISCONNECTED`, `HTTP_503` and `API_REQUEST_FAILED`. The 14.768 ms interval is the span between observed correlated events, not detection or recovery latency.

## Interpreting the counters

- Original real-event checkpoint: 19 unique events, 15 incident snapshots, two producing services, one multi-service snapshot. One snapshot was subsequently manually resolved.
- Wider historical query: 24 received, 24 accepted, 20 matched real events, zero rejected. Analysis processed 18 snapshots across all scopes; the later Incident Explorer shows 16 real snapshots.
- The Grafana dashboard with all environments and services includes four older synthetic TaskFlow events. Its 24 errors and five service labels are not the real Sentinel-only totals.
- Incident snapshots are not necessarily distinct underlying outages. Mission safety alerts in the simulated expedition are not technical failures.

For test procedures and recorded results, see [testing](../../TESTING.md) and [Sentinel validation](../sentinel-validation.md). No native broker/database log collection, autonomous remediation or public hosting is implied by this gallery.

## Screenshot gallery

### 01. Sentinel Simulator

Explorer Sentinel Simulation Lab — normal operating context and MQTT connection.

![Explorer Sentinel Simulation Lab — normal operating context and MQTT connection.](01-sentinel-simulator.png)

### 02. Sentinel Command

Star Command — business application context, simulated expedition telemetry.

![Star Command — business application context, simulated expedition telemetry.](02-sentinel-command.png)

### 03. Sentinel Field Overview

Field explorer — simulated mission risk, not a technical CoffeeOps incident.

![Field explorer — simulated mission risk, not a technical CoffeeOps incident.](03-sentinel-field-overview.png)

### 04. Browser Error Reporting

Controlled MQTT outage: scenario HTTP 503 and client-errors HTTP 204, with an earlier successful HTTP 200.

![Controlled MQTT outage: scenario HTTP 503 and client-errors HTTP 204, with an earlier successful HTTP 200.](04-browser-error-reporting.png)

### 05. Alloy Pipeline

Configured Alloy component graph: file collection, processing and Loki write.

![Configured Alloy component graph: file collection, processing and Loki write.](05-alloy-pipeline.png)

### 06. Loki Correlated Errors

LogQL query filtered by the incident request ID: three matching errors from two producing services.

![LogQL query filtered by the incident request ID: three matching errors from two producing services.](06-loki-correlated-errors.png)

### 07. Grafana Overview

Grafana overview across all selected environments/services: 24 errors, five services, including synthetic TaskFlow tests.

![Grafana overview across all selected environments/services: 24 errors, five services, including synthetic TaskFlow tests.](07-grafana-overview.png)

### 08. Grafana Error History

Historical JSON events with UTC timestamps, service, diagnostic message, request ID and synthetic=false.

![Historical JSON events with UTC timestamps, service, diagnostic message, request ID and synthetic=false.](08-grafana-error-history.png)

### 09. Coffeeops Overview

Recorded real-event checkpoint: 19 events, 15 snapshots, two services, one multi-service incident and one resolved snapshot.

![Recorded real-event checkpoint: 19 events, 15 snapshots, two services, one multi-service incident and one resolved snapshot.](09-coffeeops-overview.png)

### 10. Coffeeops Incident Rca

MQTT_CONNECTIVITY diagnosis, HIGH severity, MEDIUM confidence, two services, three events, first timeline event and resolved status.

![MQTT_CONNECTIVITY diagnosis, HIGH severity, MEDIUM confidence, two services, three events, first timeline event and resolved status.](10-coffeeops-incident-rca.png)

### 11. Coffeeops Runbook

Remaining correlated symptoms and RB-005 investigation, remediation and recovery validation.

![Remaining correlated symptoms and RB-005 investigation, remediation and recovery validation.](11-coffeeops-runbook.png)

### 12. Coffeeops Log Explorer

Later wider historical analysis: 24 received and accepted, 20 matched real events, zero rejected; 18 snapshots processed across all scopes.

![Later wider historical analysis: 24 received and accepted, 20 matched real events, zero rejected; 18 snapshots processed across all scopes.](12-coffeeops-log-explorer.png)

### 13. Coffeeops Structured Logs

Historical database connection errors: timestamps, source service, diagnostic messages and dependency.

![Historical database connection errors: timestamps, source service, diagnostic messages and dependency.](13-coffeeops-structured-logs.png)

### 14. Coffeeops Resolved

Resolved MQTT snapshot after wider analysis; 16 real matching snapshots among 18 loaded snapshots.

![Resolved MQTT snapshot after wider analysis; 16 real matching snapshots among 18 loaded snapshots.](14-coffeeops-resolved.png)

### 15. Docker Runtime

Docker Desktop: both project groups running, five CoffeeOps services expanded. Sentinel's individual containers are not expanded in this screenshot.

![Docker Desktop: both project groups running, five CoffeeOps services expanded. Sentinel's individual containers are not expanded in this screenshot.](15-docker-runtime.png)

