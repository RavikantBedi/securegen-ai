# Video delivery and recovery · 30 December 2026

All accounts and products in these exercises are fictional. Times in the logs are UTC. The new evidence was collected with local Linux processes. Earlier Windows Docker runs remain in the [historical index](../README.md).

## Follow a single order

[Open the sample MP4](zest.mp4) · [Studio](studio.png) · [Mobile](mobile.png) · [Processing](processing.png) · [Playback](playback.png) · [Credits](credits.png)

The [browser record](journey.json) and [worker trace](renderer.jsonl) share request ID `6830e4eb3eec4cb58751137690600e8b`. The browser used the built-in sample, which rasterizes the fictional product artwork as a PNG before upload. The API validated and normalized the image. No model was connected.

| Observation | Result |
|---|---|
| Submitted, replayed with the original idempotency key and reloaded | Same job ID, one reservation |
| Accepted to committed result | 41.89 seconds by database timestamps, including the required 30-second delay |
| Playback and download | Chrome advanced past one second. The 503,059-byte file contains 360 H.264 frames at 1280 × 720 over 15 s. The published sample is a copy from this synthetic job. |
| Private media | Partial content 206, out-of-range 416, second account 404, signed out 401 |
| [Separate cancelled job](cancelled.png) | A second account received 404. The owner cancelled during processing and repeated the request. Only one release was recorded. A late cancellation on the completed job returned 409. |
| Balance after both orders | 9 available, 0 held, 1 consumed |
| [Simulation journey](simulation.json) | Closed and reopened a tab, completed one job and checked ownership. This run used the standard browser path without Docker-only fault injection. |

### Failure and recovery

The renderer started late on purpose. A template request waited in Redis while the API and simulation worker served requests. [Alertmanager](offline.png) received TemplateRendererOffline. The [webhook](alerts.jsonl) recorded firing at 17:05:18.892 and resolution at 17:05:23.892 UTC after the renderer came online. These timestamps describe the alert state, not total outage length. The first waiting job entered processing and was cancelled by its owner. The next job produced the sample above.

![Dashboard with renderer recovery and the pending order](operations.png)

The [Grafana dashboard](../../../infra/grafana/boards/studio.json) includes earlier local job activity and synthetic probes. The optional AI panels have no data. The chart shows only the visible portion of the dashboard. This is a start-up drill. For a running-worker outage, allow for the 20-second heartbeat expiry before alert evaluation. See [the recovery procedure](../../runbooks/renderer.md).

### Additional checks

- [Database tests and worker drain](backend.txt) recorded 13 tests passed and one test-client deprecation warning. A separate simulation queue went from 11 waiting to 11 completed, zero balance mismatches at both checkpoints. Reapplying the migration worked on the existing v2 test database and on a new database.
- [Bounded controls](controls.json) recorded five denied admin reads, one-use history recovery, API throttling and edge throttling on the local demo.
- [The renderer suite](../../../scripts/test_template.py) decoded 360 landscape frames, 360 portrait frames and 720 square frames. It also checked motion, maximum copy length, rejection of an incorrect frame count and timeout cleanup.
- [Load measurements](../../performance/README.md) are for simulated work. A single-renderer media throughput claim would require a separate workload.

## Reproduce with Compose

Use the [quick start](../../../README.md#run-locally). Use a local Python 3.12 virtual environment and an installed Chrome with H.264 support. These commands target only the local assessment stack. For PowerShell use `$env:PLAYWRIGHT_CHANNEL="chrome"` before the browser tests and omit the inline prefix.

```sh
python -m pip install -r tests/tools.lock -r backend/requirements.lock
python -m playwright install chromium
python -m backend.verify
docker compose exec -T renderer python -m scripts.test_template
python tests/browser.py
PLAYWRIGHT_CHANNEL=chrome python tests/template_browser.py
python tests/controls.py
docker compose exec -T prometheus promtool test rules /etc/prometheus/tests.yml
```

The template journey writes to `tmp/video/template` by default. Set `EVIDENCE` to a fresh directory for each run to avoid replacing previous browser captures. The isolated backend verification uses its own temporary database. The two browser checks create synthetic accounts and orders.

## Environment and limits

Debian 13 x86-64, Python 3.12.16, repository backend lock, PostgreSQL 16.2, Redis 6.2.14, Nginx 1.26.3, Debian FFmpeg and FFprobe 7.1.6, Playwright 1.62.0 and Chrome Headless Shell 151.0.7922.34. Prometheus and promtool 3.5.0, Grafana 12.2.1, Alertmanager 0.28.1. Nginx paths and service names were adapted to local directories and loopback addresses. The worker, API, renderer, reconciler, browser probe and monitoring services ran as separate processes. The native simulation worker used 12 threads for the browser journey. The renderer processed one video at a time.

The Compose definition uses different database, broker and encoder builds. Both profiles passed Compose configuration validation. Docker startup, v3 rollback, the restricted container encoder and authenticated LM Studio were outside this native run. Check [hosted CI](https://github.com/RavikantBedi/securegen-ai/actions) separately.
