# Evidence index

**Current verification** · [30 December 2026 · Schema v3, real video, monitoring and access tests](v3/README.md). [Load tests](../performance/README.md).

## Earlier runs

The following records come from local Windows Docker Desktop runs on 29 December 2026. Machine-readable logs use UTC. Some browser views show local time. All assessment identities and product examples are fictional. Release evidence covers multiple iterations. The last section distinguishes the current builds.

## Browser and accounting · A1, B6, UX

[Register](browser/register.png) · [dashboard and initial balance](browser/dashboard.png) · [submission](browser/studio.png) · [queued](browser/queued.png) · [processing](browser/processing.png) · [completed](browser/completed.png) · [credits](browser/credits.png) · [history](browser/history.png) · [mobile](browser/mobile.png) · [denied](browser/isolation.png) · [failed](browser/failed.png) · [release](browser/released.png) · [administrator](browser/admin.png).

Run tests/browser.py with EXTENDED=1. [Journey and timestamps](browser/journey.json) · [same-origin requests](browser/network.json) · [correlated failure](trace.jsonl) · [latest edge retest](final-browser.txt). The [early failure view](balance-before.png) showed a stale navigation balance while the server was correct. Compare the refreshed view above.

[Keyboard, pagination, status filtering and retry](history-check.txt) were verified with python -m scripts.history_check. Eleven orders used ten credits and released one failed reservation.

## Infrastructure, load and monitoring · A2–A4

- python -m backend.verify ran 11 tests and then 11 real jobs. [Initial](backend-check.txt) · [trigger guard](guard.txt) · [repeat](backend-retest.txt) · [latest](regression.txt) · [live migration](migration.txt).
- scripts/deploy.py with v2a, v2b and v2a --rollback. [Browser receipts and image tags](rollback-release.txt) · [restored data](rollback-database.txt) · [publisher stopped and resumed](rollback-alert.jsonl).
- scripts/observe.py on a private test browser. [Grafana](operations.png) · [Alertmanager firing](firing.png) · [resolution](resolved.png) · [timing](drill.json) · [security notifications](alerts.jsonl) · [security screenshot](security-alerts.png). The old LocalModelOffline warning in the first drill came from duplicate registration in the API. AI metrics now use a worker-only registry.
- [Performance report](../performance/README.md) · [summary capture](performance.png) · [v2 wave](v2-wave.json) · [isolated queue counts](v2-wave-queue.csv). scripts/evidence.py renders the k6 JSON and captures the comparison. The v2 repeat had 50 acceptances and 50 settlements with 1,129.51 ms submit p95 and 65.06 s completion p95.

## Security and incident · B5–B7

[Postmortem](../incident-response/postmortem.pdf) · [findings](../security/README.md) · [DB privileges before](privileges-before.png) and [after](privileges-after.png) · [headline before](ai-headline-before.png) and [after](ai-headline-after.png) · [bounded control retest](final-controls.json) · [secret scan](secrets.txt). Security screenshots capture the saved raw checks. [GitHub Actions verification](https://github.com/RavikantBedi/securegen-ai/actions/runs/52567214003) started on the first public push. The hosted secret scan passed. Check the run for the other gates.

## AI and current build scope

[Model procedures](../ai.md) · [SQL timings](ai-timing.csv) · [saturation samples](ai-samples.csv) · [submission](ai-studio.png) · [draft](ai-review.png) · [playback](ai-playback.png) · [download and cross-account denial](ai-notebook-retake.jsonl). Chrome 159 ran scripts/ai_browser.py. The first playback assertion was incompatible with the page policy. Polling the video element directly passed without weakening CSP.

The original running worker produced all model-backed results. The reduced image built later passed [three render fixtures](reduced-render.jsonl) and [cooldown regression](ai-cooldown.txt). Its [image scan](trivy-media-final.csv) supersedes the initial [media package scan](trivy-media.csv) for future builds. Authenticated rendering on that replacement image is pending. The original worker was left untouched. The deployed edge passed the final browser run and [rescan](nginx-final.txt). [Probe](trivy-probe.csv), [API](trivy-app.csv) and [dependency](dependencies.txt) findings require review.

[Final ledger check](ledger-final.txt) found zero invalid balances and zero duplicate settlements across 221 orders at 12:04 UTC.
