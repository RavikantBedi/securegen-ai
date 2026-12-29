# SecureGen AI

A local advertising studio for the EDXSO DevSecOps and Product Security assessment. Submit a generation, leave the browser, then return to a persistent job and an auditable credit history. All demonstration accounts, products and data are fictional.

**Verified locally · Production deployment on hold**

[![Main branch checks](https://github.com/RavikantBedi/securegen-ai/actions/workflows/verify.yml/badge.svg?branch=main)](https://github.com/RavikantBedi/securegen-ai/actions/workflows/verify.yml?query=branch%3Amain) · [Dependency and image remediation](docs/security/recheck.md)

[Quick start](#start-on-a-clean-machine) · [Screenshots](#screenshot-gallery) · [Architecture](#how-it-works) · [Evidence](docs/evidence/README.md) · [Requirements](.project-memory/REQUIREMENTS_MATRIX.md) · [Submission](submission/README.md) · [AI disclosure](.project-memory/AI_USAGE.md)

![Signed-in studio](docs/evidence/browser/dashboard.png)

## Verified results

| Assessment | Local result | Evidence |
|---|---|---|
| Credit integrity | 221 orders checked, zero invalid balances or duplicate settlements | [Ledger audit](docs/evidence/ledger-final.txt) |
| Queue performance | Three 50-user runs settled all 150 jobs. Increasing simulation concurrency from 10 to 25 reduced completion p95 from 153.02 s to 64.56 s. | [k6 report](docs/performance/README.md) |
| Incident detection | Incorrect Generate destination detected in 40.12 s while the API remained healthy | [Browser drill](docs/evidence/drill.json) |
| Private inference | Five fictional products generated playable ads. Six jobs succeeded and two failed with their credits released. | [AI evidence](docs/ai.md) |
| Release recovery | Same-schema rollback and separate database restore preserved the original charge | [Runbook](docs/deployment/README.md) |

The application runs locally. Review the [open security findings](docs/review.md) before considering production use.

## Start on a clean machine

Use Docker Desktop in Linux container mode or Docker Engine with Compose v2, Python 3.12 and network access for initial image and dependency downloads. Run these commands in PowerShell 7 or a POSIX shell. If you already cloned the repository, start with the setup script from its root.

```sh
git clone https://github.com/RavikantBedi/securegen-ai.git
cd securegen-ai
python scripts/setup.py
docker compose build
docker compose up -d --wait
docker compose ps
```

Visit [SecureGen AI](http://127.0.0.1:8080), register a fictional address ending in `.test` and choose a unique password of 10–128 characters. A synthetic assessment account receives ten credits. In Studio submit one simulation, note its job ID, close the tab, then sign in again. A worker sleeps for 30 seconds. The simulation produces a receipt and consumes one credit. It does not create a video. History retains timestamps and attempts. If both attempts fail, the worker releases the hold. A manual retry is a new order.

The first command generates a private, ignored .env file if absent. Do not prepopulate it from empty placeholders. [.env.example](.env.example) lists settings. The migration service creates the schema and runtime role before the API and workers start. Redis and PostgreSQL store data in named volumes. The separate synthetic browser generates periodic real jobs while running. Stop it with `docker compose stop probe` when no longer assessing the service. An offline probe raises an alert. Stop the entire stack with `docker compose --profile ai stop`. Retain the environment and volumes.

### Optional private LM Studio mode

Follow [the model guide](docs/ai.md). Use a fresh private token and enable both AI_ENABLED and the ai Compose profile. The model is Qwen3 VL 8B through the Windows host. It sees a normalized image, analyzes it and drafts copy and three scenes. Check claims and edit headlines before approval. The worker then performs the simulation delay and encodes a silent template MP4. Playback, download and second-account denial were [observed in Chrome](docs/evidence/ai-notebook-retake.jsonl). No neural video generation, paid fallback, public inference endpoint or remote worker is configured. The optional first media build compiles FFmpeg and takes extra time.

![Real browser video preview](docs/evidence/ai-playback.png)

## Screenshot gallery

Expand a section to inspect the local assessment screenshots. The [evidence index](docs/evidence/README.md) links each exercise to its commands and raw records.

![Measured k6 runs](docs/evidence/performance.png)

<details>
<summary>Account, studio and job lifecycle</summary>

**Registration**

![Registration](docs/evidence/browser/register.png)

**Generation settings**

![Generation settings](docs/evidence/browser/studio.png)

**Queued job and reserved credit**

![Queued job and reserved credit](docs/evidence/browser/queued.png)

**Active worker**

![Active worker](docs/evidence/browser/processing.png)

**Completed simulation**

![Completed simulation](docs/evidence/browser/completed.png)

**Persistent history**

![Persistent history](docs/evidence/browser/history.png)

**Mobile history**

![Mobile history](docs/evidence/browser/mobile.png)

**Operator view**

![Operator view](docs/evidence/browser/admin.png)

</details>

<details>
<summary>Credit accounting and access control</summary>

**Settled charge**

![Settled charge](docs/evidence/browser/credits.png)

**Cross-account denial**

![Cross-account denial](docs/evidence/browser/isolation.png)

**Failure after two attempts**

![Failure after two attempts](docs/evidence/browser/failed.png)

**Released reservation**

![Released reservation](docs/evidence/browser/released.png)

**Earlier navigation balance before the refresh fix**

![Earlier navigation balance before the refresh fix](docs/evidence/balance-before.png)

</details>

<details>
<summary>Local AI and script review</summary>

**Image and product brief**

![Image and product brief](docs/evidence/ai-studio.png)

**Review the generated scenes**

![Review the generated scenes](docs/evidence/ai-review.png)

**First notebook submission**

![First notebook submission](docs/evidence/ai-studio-first.png)

**First draft with claims requiring review**

![First draft with claims requiring review](docs/evidence/ai-review-first.png)

</details>

<details>
<summary>Monitoring and incident response</summary>

**Grafana operations dashboard**

![Grafana operations dashboard](docs/evidence/operations.png)

**Incorrect frontend destination detected**

![Incorrect frontend destination detected](docs/evidence/firing.png)

**Alert cleared after recovery**

![Alert cleared after recovery](docs/evidence/resolved.png)

**Authorization and volume alerts**

![Authorization and volume alerts](docs/evidence/security-alerts.png)

</details>

<details>
<summary>Security fixes and retests</summary>

**Database privileges before**

![Database privileges before](docs/evidence/privileges-before.png)

**Restricted database privileges**

![Restricted database privileges](docs/evidence/privileges-after.png)

**Original headline validation**

![Original headline validation](docs/evidence/ai-headline-before.png)

**Corrected headline limit**

![Corrected headline limit](docs/evidence/ai-headline-after.png)

</details>

## How it works

![System](docs/architecture/system.svg)

The frontend uses plain HTML, CSS and JavaScript behind unprivileged Nginx. Same-origin routes eliminate a separate browser API host setting. Python FastAPI validates requests and checks opaque database sessions. No client-side balance is authoritative. PostgreSQL locks the account and creates the job and reservation in one transaction. Redis delivers waiting IDs. A dedicated reconciler republishes pending rows and recovers expired leases. The worker claims a specific attempt before processing. The v2 state trigger creates one terminal ledger entry, enforced by a unique index. A lost acknowledgement can cause repeated work. It cannot authorize a second settlement for the same job.

- [API and retry semantics](docs/api/README.md) · [ER diagram and accounting](docs/architecture/data.md) · [recovery scenarios](docs/resilience.md).
- [Security boundaries, controls and findings](docs/security/README.md) · [independent review](docs/review.md). To initialize a local administrator, independently verify a registered account, then run `docker compose run --rm --no-deps migrate python -m backend.admin EMAIL` with its exact normalized address. Existing sessions are revoked. Sign in again.
- [Operations](docs/monitoring/README.md) · [Grafana](http://127.0.0.1:3000/d/studio/operations) · [Prometheus](http://127.0.0.1:9090) · [Alertmanager](http://127.0.0.1:9093). The dashboard visualizes real API, queue, worker, billing, security and AI activity. The local alert receiver writes JSON to `docker compose logs inbox`.
- [Deploy, restore and roll back](docs/deployment/README.md) · [incident response](docs/runbooks/incident.md) · [fictional postmortem](docs/incident-response/postmortem.pdf).

## Reproduce the checks

With the simulation stack running, create and activate an isolated Python 3.12 virtual environment. On Windows use `python -m venv .venv` then `.venv\Scripts\Activate.ps1`. On POSIX use `python3.12 -m venv .venv` then `. .venv/bin/activate`.

```sh
python -m pip install -r tests/tools.lock
python -m playwright install chromium
python scripts/preflight.py
python -m backend.verify
docker compose run --rm --no-deps api python -m scripts.test_ai_safety
python tests/browser.py
python tests/controls.py
python scripts/observe.py
```

Set EXTENDED=1 for administrator and controlled failure tests. EVIDENCE can direct browser records to a new folder. The tests use synthetic accounts and create actual jobs. The database suite starts isolated containers with temporary data. Run only in a local assessment. [Load commands and raw measurements](docs/performance/README.md) separate 50-user submission latency from worker completion. [CI](.github/workflows/verify.yml) also defines secret, dependency and container scans. No remote pass is claimed.

## Troubleshooting

- If Compose cannot connect, start the Docker Linux engine. If a port is busy, review PORT, GRAFANA_PORT, PROM_PORT and ALERT_PORT and adjust verification URLs accordingly. The supplied drills assume default loopback ports.
- If startup stops, inspect `docker compose logs migrate api`. A missing v2 trigger intentionally blocks startup. Never reuse v1 writers after upgrading.
- If a job waits, inspect `docker compose logs worker reconcile`, check Redis depth and verify the heartbeat. For an AI draft, approval is required before rendering. Open orders expire after one hour. Media expires after seven days.
- If local inference is offline, check the model list and private Docker-host route. Failed AI work releases its credit. A separately selected simulation works without a model.
- Only local HTTP is supported. Review [GitHub Actions](https://github.com/RavikantBedi/securegen-ai/actions) for current checks and [known issues](.project-memory/KNOWN_ISSUES.md) for release blockers.
