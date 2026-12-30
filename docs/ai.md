# Private AI operations

## Build status

The enhanced workflow results below used the original worker. A subsequent minimal FFmpeg build passed [three aspect ratios](evidence/reduced-render.jsonl) with synthetic images. The new worker needs an authenticated rerun using a rotated private credential before promotion.

## Choosing the pipeline

With `AI_ENABLED=false`, the default Template video mode renders an MP4 from your own copy without calling a model. Select Queue simulation for the assignment delay and receipt. It runs without a model and produces a completion record after a real 30 second worker sleep. It does not create video. Set `AI_ENABLED=true` and start the **ai** Compose profile together for enhanced mode. An AI request never switches to the simulation pipeline. No hosted inference service or remote-worker tunnel is configured.

Open LM Studio on the Windows host, load `qwen/qwen3-vl-8b` with vision support, and start its authenticated server privately on port 1234. Keep the listener private. Docker Desktop reaches `http://host.docker.internal:1234/v1`. A Windows process uses `http://127.0.0.1:1234/v1`. Use the project's normal local setup first. In PowerShell 7 supply the new token interactively without embedding it in commands.

```powershell
$env:AI_ENABLED = "true"
$env:LMSTUDIO_API_KEY = Read-Host "Private LM Studio token" -MaskInput
docker compose --profile ai up -d --build
Remove-Item Env:LMSTUDIO_API_KEY
docker compose exec -T aiworker python -m scripts.verify_lmstudio
docker compose exec -T aiworker python -m scripts.test_vision_inference
docker compose exec -T aiworker python -m scripts.test_ai_generation
docker compose exec -T aiworker python -m scripts.test_storyboard
docker compose exec -T aiworker python -m scripts.test_video_rendering
docker compose exec -T aiworker python -m scripts.verify_ai_pipeline
```

Keep the same variables available for subsequent Compose recreations. A Docker administrator can read environment variables. Avoid logging Compose configuration, request payloads and model output. Verify LM Studio log retention separately. Rotate any previously shared token. If Docker Desktop cannot reach the private server, leave the application in simulation mode and investigate local routing. Do not publish port 1234. Run probes serially with no other inference in flight. Standalone probes run outside the worker queue.

## Operator walkthrough

1. Register a fictional account. Select local AI. Upload a synthetic JPEG or PNG, up to 4 MiB, each dimension 32–4096 pixels, at most 12 megapixels. The API checks format, decodes, removes metadata, resizes to fit 960 pixels and stores a private JPEG in PostgreSQL.
2. One reservation accompanies the job. The API queues an ID, with at most eight unfinished AI jobs including reviews. The private worker consumes the AI queue with concurrency one. Three calls request a visible product description with separate suggestions, an ad script and a three-scene board. Only the first call includes the JPEG. Pydantic validates each response. The adapter accepts structured content only. No model tools run, no model URLs are fetched and raw reasoning fields are discarded.
3. Check facts, wording and product claims before approval. Review the scene headlines especially. These appear on screen. Voiceover and creative direction remain text. Save edits and approve. Approval persists a revision, then the worker sleeps 30 seconds and renders three title cards with the validated photo and headlines, using cuts or fades. This silent H.264 template is not neural video generation. FFprobe checks codec, pixel format, dimensions, nonzero size and duration before settlement. Output is restricted to the owner. The reconciler clears video and image bytes seven days after termination. Records and scripts persist.
4. Approval reuses the stored draft. A failure before the review checkpoint can repeat earlier inference. The adapter defaults to two extra attempts per call, a 120 second HTTP timeout, 1024 output tokens and temperature 0.4. A 20 second cooldown follows exhaustion. HTTP timeout is per network operation. Queue reconciliation bounds unfinished work at one hour, including user review time. A terminal failure releases the reservation.
5. For an isolated test of all five fictional fixtures, append `--all` to the last command. This posts each product serially, approves an edited CTA headline, downloads and probes the owner video, checks anonymous rejection, verifies job history and ledger, and records process metrics. The script creates synthetic accounts and leaves their data for evidence. It requires an isolated assessment database. Never run this test against a production deployment.

## Offline drill

Use a disposable assessment stack with no active jobs. Keep the private endpoint running on the host. Apply the test-only override below to point just the isolated AI container at its own unused loopback. Keep the credential in the operator's process for the final restore, and clear it afterwards.

```powershell
docker compose -f compose.yaml -f scripts/ai-offline.yaml --profile ai up -d --no-deps aiworker
docker compose exec -T aiworker python -m scripts.verify_ai_pipeline --offline
docker compose --profile ai up -d --no-deps aiworker
docker compose exec -T aiworker python -m scripts.verify_lmstudio
```

Inspect `ai_available`, attempts by result, reported token totals, inference and rendering histograms, and `render_failures_total` on the worker's internal port 9101. Availability measures advertisement of a model identifier. Full inference probes establish actual usability. Metrics reset on worker recreation.

## Evidence and limits

### Running the browser verification

Use a local assessment instance with AI enabled and an idle inference worker. Install the host verification requirements from `tests/tools.lock` in a virtual environment. The following PowerShell commands use Chrome for H.264 support. The test creates fictional accounts, uploads a synthetic notebook, edits one headline after generation, approves it, checks playback and download and verifies that a second account receives a 404 for the same file. Its screenshots use synthetic data. The script writes to fixed screenshot paths, so save previous evidence elsewhere before repeating.

```powershell
$env:PLAYWRIGHT_CHANNEL = "chrome"
python -m scripts.ai_browser
```

### Verification record

All examples are fictional. Elapsed times include status polling. A draft needs approval before rendering. In the automated assessment this takes only a few seconds. The real operator may take longer.

| Synthetic case | Measured behavior | Evidence |
|---|---|---|
| Coffee mug | A request timed out during inference. Model recovery produced a draft for review in 254.389 s. Completion took 288.560 s. The worker returned a 15 s, 720 × 720 H.264 file and consumed one credit. | [Mug](evidence/ai-e2e.jsonl) |
| Water bottle | Review took 94.653 s and completion 130.991 s. FFmpeg decoded the downloaded file. | [Serial examples](evidence/ai-products.jsonl) |
| Headphones, original visit | The storyboard stage ended in a provider failure. A second worker attempt began during the model cooldown and failed immediately. The job ended after 116.912 s. The ledger shows one hold and one release. | [Stage record](evidence/ai-products.jsonl), [ledger](evidence/ai-first-headphones-ledger.txt) |
| Notebook, first browser visit | Chrome reached review at 188.046 s, approved the edited draft at 190.234 s and observed success at 227.734 s. A Playwright string predicate failed during playback verification because the page blocks eval. The test was corrected to read the video element directly. CSP remains enforced. | [First browser run](evidence/ai-notebook.jsonl), [ledger](evidence/ai-first-notebook-ledger.txt) |
| Headphones, fresh submission | Three validated scenes. The client observed completion after 315.584 s including a second queue visit. The file decoded as 15 s of 720 × 720 H.264. Exactly one credit was consumed. | [Second series](evidence/ai-recheck.jsonl) |
| Backpack | Review at 136.872 s. The client observed completion at 171.072 s and decoded a 53,982-byte square H.264 file. Exactly one credit was consumed. | [Backpack](evidence/ai-recheck.jsonl) |
| Notebook, browser retest | The job took 289.375 s including queue waits. Chrome played the 15 s, 1280 × 720 result beyond 1.11 s. The owner downloaded 61,537 bytes. A second registered account received HTTP 404. Exactly one credit was consumed. | [Browser events](evidence/ai-notebook-retake.jsonl), [upload](evidence/ai-studio.png), [review](evidence/ai-review.png), [playback](evidence/ai-playback.png) |
| Unavailable provider | With the test-only override, the worker could not reach the endpoint. Three failed provider requests preceded a terminal failure. At 6.142 s the ledger showed a release and all ten credits available. Restoring the private endpoint allowed a new text request. | [Outage](evidence/ai-offline.jsonl), [restoration](evidence/ai-restored.jsonl) |

### Resource observations

All five product types produced at least one successful video. At the end of these checks, six of eight AI jobs had succeeded. Each had a saved revision, a nonempty video and one debit. The deliberate outage and first headphones failure each left one release. No jobs remained pending. The two failures in this small diagnostic series do not estimate the model's production failure rate.

The [stage timings](evidence/ai-timing.csv) use timestamps from PostgreSQL. The [query](evidence/ai-timing.sql) sums the time spent in each recorded stage, including multiple queue visits before and after approval. Model stage time includes validation, recovery and retry overhead. Elapsed time includes human or automated review. The browser samples completion separately. To reproduce in PowerShell use `Get-Content -Raw docs/evidence/ai-timing.sql | docker compose exec -T db psql -U postgres -d securegen --csv`.

The [resource samples](evidence/ai-samples.csv) use the first GPU reported by NVIDIA on the Windows host, the private worker container and the assessment database. One notebook sample reported 3,904 of 4,096 MiB in use, 100% GPU activity, worker CPU at 0.02%, one processing job and none waiting. The model runs on the host. Device-wide usage may include other applications. Worker process metrics exclude LM Studio memory. These point samples do not establish sustained utilization or safe capacity for more concurrent requests. Keep the worker concurrency at one.

Run these PowerShell commands repeatedly during a single assessment job. Each observation in the CSV starts with a UTC timestamp, followed by the three sequential measurements. The sampling loop waited eight seconds after each group.

```powershell
(Get-Date).ToUniversalTime().ToString("o")
nvidia-smi --query-gpu=utilization.gpu,memory.used,memory.total --format=csv,noheader,nounits | Select-Object -First 1
docker stats --no-stream --format '{{.CPUPerc}},{{.MemUsage}}' securegen-aiworker-1
docker compose exec -T db psql -U postgres -d securegen -Atc "select concat_ws(',',count(*) filter(where status in ('queued','retrying')),count(*) filter(where status='processing'),count(*) filter(where status='review')) from jobs where mode='ai'"
```

### Regression checks

| Observation | Consequence | Correction and regression |
|---|---|---|
| The first standalone verifier followed a local 302. | A redirect could move a request beyond its approved endpoint. No private data was supplied in this test. | Disable redirects and proxies, validate loopback or Docker host explicitly. [Before](evidence/ai-probe-before.jsonl) and [after](evidence/ai-probe-after.jsonl) show the destination paths from a credential-free isolated test. |
| The shared string type took precedence over the shorter headline field limit. | A 51-character heading passed draft validation and could exceed layout space. | Use an annotated constraint. [Before](evidence/ai-headline-before.jsonl) and [after](evidence/ai-headline-after.jsonl) compare generated schema lengths. In these captures, `rejected` indicates whether the schema bound equals 50. The [unit test](evidence/ai-safety.txt) exercises actual rejection. |
| Importing validators in the API registered an idle worker gauge, creating a false provider outage. | The worker was online even as the API's unused gauge read zero. | A separate Prometheus registry now exports AI telemetry from the worker only. The registry test also checks the default registry for leakage. |
| The first headphones job retried within the 20-second cooldown and exhausted its second attempt without reaching the provider. | Jobs delivered during a brief outage could lose a retry. | The updated source waits for cooldown before a new delivery. The [regression test](evidence/ai-cooldown.txt) verifies this using controlled timing. The successful new headphones submission used the previously running worker and does not demonstrate the new timing behavior. |

```sh
docker compose exec -T aiworker python -m unittest -v scripts.test_ai_safety
docker compose exec -T aiworker python -m scripts.test_ai_redirects
```

### Measurement scope

The [first notebook draft](evidence/ai-review-first.png) described durability and blank pages. A cover image does not establish either claim. Treat visible materials as a hypothesis too. An operator must remove unsupported claims, including script text that will not be shown in the rendered file. The automated test approves fictional content to exercise the flow only. The draft editor cannot independently certify product claims.

[Docker probes](evidence/ai-docker.jsonl) · [Structured generation](evidence/ai-generation.jsonl) · [Template tests](evidence/ai-render.jsonl) · [Authenticated workflow](evidence/ai-e2e.jsonl). The standalone rendering tests use a marked fixture in the test harness only. Model output may contain unsupported claims despite the instruction to use visible facts. Human review is necessary. The context guard uses character limits and image scaling, not model-specific token counts. Multilingual shaping, mixed fonts and real GPU headroom require deployment-specific checks. Run `python -m scripts.test_ai_redirects` for the local credential-free verifier regression.
