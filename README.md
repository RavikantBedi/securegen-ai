# SecureGen AI

**Turn a product photo into a downloadable ad, then trace the job from the browser to the credit ledger.** SecureGen runs on a local Docker host. The default studio produces a silent, three-scene H.264 video without a model, an API key or a paid service.

[Download the 15 s sample](https://raw.githubusercontent.com/RavikantBedi/securegen-ai/feature/studio-video-delivery/docs/evidence/v3/zest.mp4) · [Run locally](#run-locally) · [Review the evidence](docs/evidence/v3/README.md) · [EDXSO submission index](submission/README.md)

![A completed fictional Zest ad, the MP4 player, credit balance and processing timeline](docs/evidence/v3/playback.png)

## Run locally

Install Docker Engine or Docker Desktop with Linux containers, Compose v2 and Python 3.12. The first build downloads the images and compiles a restricted FFmpeg encoder. Use a fresh checkout for the commands below. For an existing installation, follow the [schema v3 upgrade and rollback guide](docs/deployment/README.md) first.

```sh
git clone -b feature/studio-video-delivery https://github.com/RavikantBedi/securegen-ai.git
cd securegen-ai
python scripts/setup.py
docker compose build
docker compose up -d --wait
docker compose ps
```

1. [Create a local account](http://127.0.0.1:8080/#register) with a fictional address ending in `.test` and a unique password of at least ten characters. Each demo account receives ten credits.
2. Open **Studio → Use sample** or choose a fictional product photo. Edit the title, description and call to action. Pick 15 or 30 seconds and landscape, square or portrait.
3. Select **Generate video**. The server holds one credit. Close the tab, reopen [History](http://127.0.0.1:8080/#jobs) and follow the timeline. The worker waits 30 seconds for the assignment, then encodes and checks the file.
4. Play or download the MP4. Try cancelling a second pending job, then open **Credits** to compare the debit and the release.

The setup script generates an ignored `.env` once. Keep it private. Stop with `docker compose stop` to preserve data. The synthetic browser creates simulation jobs every 45 seconds while running. Use `docker compose stop probe` when idle. Expect a monitoring alert if you leave Prometheus running.

| Studio mode | Input | Result |
|---|---|---|
| Template video · default | JPEG or PNG up to 4 MiB and short English copy | Three animated scenes, 24 fps, private MP4 |
| Queue simulation | Title and description | Completion receipt after the worker delay. This mode also costs one demo credit. |
| [Local AI](docs/ai.md) · optional | Image, brief and a private LM Studio vision model | Editable storyboard and human approval before template encoding |

All products, accounts and credits in this assessment are fictional. The downloadable sample is an explicitly published copy of the bundled example. The app itself checks ownership on media requests.

<details>
<summary>See the studio, mobile layout and credit history</summary>

![Desktop studio with preview and export controls](docs/evidence/v3/studio.png)

[Mobile studio](docs/evidence/v3/mobile.png) · [In progress](docs/evidence/v3/processing.png) · [Cancelled](docs/evidence/v3/cancelled.png) · [Credit history](docs/evidence/v3/credits.png)

</details>

## What happens after Generate

![System architecture from browser through Nginx, API, PostgreSQL, Redis and workers to monitoring](docs/architecture/system.svg)

| Event | System behavior |
|---|---|
| Submit or resend | `POST /api/generate` commits the job and hold together, then returns HTTP 202. Reusing an idempotency key for the same request returns the original job. A changed request gets 409. |
| Worker interrupted | PostgreSQL keeps the work record. The reconciler republishes outstanding jobs to Redis. A lease and attempt number prevent a late worker from settling a newer attempt. |
| Cancel during processing | `POST /api/jobs/{id}/cancel` locks the owner's job. A cancellation releases the credit once. If completion won the race, the API returns 409. An encoder already running can finish, but its late result cannot be charged. |
| Retrieve output | `GET /api/jobs/{id}` returns stages and a request ID. The private `/video` route supports byte ranges for seeking. The reconciler purges image and video bytes after seven days. |

[HTTP API](docs/api/README.md) · [State transitions and ledger](docs/architecture/data.md) · [Trust boundaries](docs/architecture/security.svg) · [Security findings](docs/security/README.md) · [Incident postmortem](docs/incident-response/postmortem.pdf)

## Operate and verify

Open [Grafana](http://127.0.0.1:3000/d/studio/operations) as `admin` with your generated Grafana password. Compare pending jobs in PostgreSQL with Redis queue depth, worker heartbeats and the age of the oldest job. Use the request ID and job ID to follow one order through the logs.

```sh
docker compose logs --since 10m api reconcile renderer inbox
docker compose exec -T prometheus promtool test rules /etc/prometheus/tests.yml
```

![Live Grafana dashboard during a renderer recovery exercise](docs/evidence/v3/operations.png)

| Question | Evidence |
|---|---|
| Did a browser really play and download the video? | [Playback and access checks](docs/evidence/v3/journey.json) · [Worker trace](docs/evidence/v3/renderer.jsonl) |
| What if the renderer disappears? | [Alert firing](docs/evidence/v3/offline.png) · [Resolution](docs/evidence/v3/alerts.jsonl) · [Recovery runbook](docs/runbooks/renderer.md) |
| Can 50 users submit at once? | [100 of 100 jobs settled across two simulation bursts](docs/performance/README.md) · [k6 script](tests/load.js) |
| What blocks a release? | [CI workflow](.github/workflows/verify.yml) · [Scan policy](docs/security/README.md) · [Open issues](.project-memory/KNOWN_ISSUES.md) |

**Scope.** This is a local DevSecOps assessment. The new browser, database and monitoring evidence was collected with native Linux processes. Docker image builds, release gates and the optional authenticated model path require separate verification. Public deployment still needs TLS, stronger database isolation, independent alert delivery and an operational recovery plan.

[Reproduce the checks](docs/evidence/v3/README.md) · [AI assistance disclosure](.project-memory/AI_USAGE.md)
