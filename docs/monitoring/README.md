# Operator dashboard and alerts

[Renderer recovery drill](../evidence/v3/README.md) · [Dashboard](../evidence/v3/operations.png) · [Response steps](../runbooks/renderer.md)

Track template deliveries using renderer heartbeat, PostgreSQL pending count, Redis depth, oldest unfinished age and five-minute failures. The failure recording rule subtracts owner cancellations. The regular browser probe selects simulation and checks submission on the shared endpoint. It does not exercise every template-specific input or decode video. Run the separate Chrome journey for playback and download.

Open [Grafana](http://127.0.0.1:3000/d/studio/operations), user admin with the locally generated Grafana password. [Prometheus](http://127.0.0.1:9090) and [Alertmanager](http://127.0.0.1:9093) are loopback only. Check the [provisioned queries](../../infra/grafana/boards/studio.json) and [live screenshot](../evidence/operations.png). Request rates use API counters, error percentage counts 5xx, p95 uses histogram buckets, queue depth uses Redis sorted-set cardinality, failure rate uses the change in cumulative failed rows and worker state uses Redis heartbeat expiry. Missing data is unknown. Job counts include fictional monitoring activity. The unconfigured AI target can be down in simulation.

Every 45 seconds an isolated browser registers or signs in, clicks Generate and checks a real 202 and detail route. This probe covers submission. Workers, failures and outstanding holds need separate checks. Probe accounts consume their own synthetic grants and create lasting records. Stop the probe when the assessment is idle. Scrapes and evaluations run every five seconds. Most conditions hold ten seconds, grouping adds two seconds, notifications arrive at a local webhook. Inspect `docker compose logs inbox` for firing and resolution. No off-host paging is configured. A host outage also removes this monitor.

| Condition | First response |
|---|---|
| Missing or failed browser, stale over 120 s | Check same-origin routing, browser console and last release. Roll back a bad frontend. |
| Missing simulation heartbeat or API scrape | Inspect API, worker, Redis, PostgreSQL and leases. |
| Publisher heartbeat lost for 15 s | Restart reconcile. Check delivery timestamps and expired holds. |
| Waiting simulations over 20 or failed jobs increase above 2 in five minutes | Inspect attempts and latency before increasing threads. |
| Any ledger mismatch | Pause submissions and reconcile per-owner entries. Preserve the database first. |
| Three denials or two application throttles in two minutes | Inspect synthetic traffic, session scope and abuse. Separate legitimate shared clients. |
| AI unavailable, over 2 bad calls in five minutes, any timeout, AI backlog above 3 or render failure | Verify model identity, memory, queue and FFprobe. Keep simulation usable. |

[Exact rules](../../infra/prometheus/rules.yml) govern comparisons. Security counters cover FastAPI, excluding edge-only rejections. Logs use job and request identifiers. Start with [this failed journey](../evidence/trace.jsonl) and correlate the browser ID with the two worker attempts. No centralized durable log shipper is configured.

Run `python scripts/observe.py` from the configured verification environment while healthy. It intercepts only the test browser's script, substituting localhost for generation. Normal users retain the original asset. [Measured alert](../evidence/drill.json) fired after 40.12 seconds with healthy readiness and resolved 20.14 seconds after restoration. [Firing](../evidence/firing.png) · [resolved](../evidence/resolved.png) · [security events](../evidence/alerts.jsonl) · [publisher interruption](../evidence/rollback-alert.jsonl). Clear a stuck drill flag with `docker compose exec -T probe python -c "from pathlib import Path; Path('/tmp/drill').unlink(missing_ok=True)"`.
