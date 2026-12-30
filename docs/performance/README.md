# Queue performance

## Schema v3 · 30 December 2026 UTC

Each burst used 50 fictional accounts. After serial registration and login, k6 submitted one simulation per account, polled its job and checked the final balance. Each run used a single worker process. Only the number of simulation threads changed between runs.

| Measurement | 20 threads | 25 threads |
|---|---:|---:|
| Accepted / settled / failed | 50 / 50 / 0 | 50 / 50 / 0 |
| HTTP requests including setup and polls | 1,104 | 962 |
| HTTP errors | 0% | 0% |
| HTTP requests per second | 8.81 | 10.14 |
| Jobs settled per second including setup | 0.399 | 0.527 |
| Submission p95 | 636.20 ms | 648.18 ms |
| Completion p50 | 61.88 s | 47.66 s |
| Completion p95 | 92.64 s | 64.22 s |
| Peak sampled waiting jobs | 30 | 25 |
| Raw data | [k6](../evidence/v3/wave20.json) · [SQL](../evidence/v3/wave20.csv) | [k6](../evidence/v3/wave25.json) · [SQL](../evidence/v3/wave25.csv) |

The limit was worker availability. At 20 threads, 10 of 50 orders needed a third 30-second processing wave. At 25 threads, two waves were sufficient. Observed completion p95 fell by 30.7% while submission p95 rose by about 12 ms. The database samples end at 50 successes and zero failures on both runs. Timing includes client polling. Two bursts cannot establish sustained capacity, and sleeping simulation slots do not predict video encoding throughput. The default template renderer still handles one video at a time.

### Reproduction conditions

The [native Linux environment](../evidence/v3/README.md#environment-and-limits) reported nine logical CPUs via nproc. No per-process CPU or memory limit was set by this test. A fresh test database served both runs. Nginx, one Uvicorn process, Redis, PostgreSQL, the reconciler and one simulation worker ran on the same host. No model, video renderer, browser probe or monitoring stack participated. Other host activity was uncontrolled.

Use [tests/load.js](../../tests/load.js) with k6 1.3.0. For the native local run the only script substitution was changing the Compose service origin from `http://edge:8080` to `http://127.0.0.1:8080`. The wave labels were sg20 and sg25. The worker started with `WORKER_CONCURRENCY=20`, then restarted with 25 after the first run drained. Run `k6 run --quiet -e WAVE=sg20 tests/load.js` with the matching label each time on a dedicated assessment stack. Sample the [wave-specific SQL](../../scripts/wave.ps1) every three seconds. The CSV counts PostgreSQL states, not Redis sorted-set entries. The older Compose runner below uses a different environment.

## Results · 29 December 2026 UTC

Each k6 virtual user submitted one authenticated simulation and polled it to a terminal state. Each checked its own account for 9 available, zero reserved and one consumed. The 50 submissions arrived in a burst after serial account setup.

| Measurement | 10 threads | 25 threads |
|---|---:|---:|
| Submitted / succeeded / failed | 50 / 50 / 0 | 50 / 50 / 0 |
| Total HTTP requests including setup and polling | 1,713 | 974 |
| HTTP error rate | 0% | 0% |
| All HTTP requests per second | 8.84 | 9.51 |
| Jobs settled per second including setup | 0.258 | 0.488 |
| Run duration from count / rate | 193.71 s | 102.46 s |
| Submit mean / median | 864.91 / 912.02 ms | 632.06 / 655.75 ms |
| Submit p95 / p99 | 982.57 / 992.94 ms | 688.28 / 693.31 ms |
| Completion mean / median | 93.02 / 92.18 s | 48.26 / 49.81 s |
| Completion p95 / p99 | 153.02 / 156.34 s | 64.56 / 64.93 s |
| Last observed completion | 159.23 s | 65.23 s |
| Peak sampled waiting jobs | 40 | 26 |
| First empty waiting queue after burst | ~129 s | ~35 s |

The first sustained limit was available simulation slots. With ten occupied for 30 seconds each, forty requests waited. Increasing parallel sleepers to 25 allowed two waves. The final active slots continued processing after the waiting count hit zero. Polling adds several seconds to observed latency. The shorter run needed fewer status requests. A single comparison cannot attribute the improved POST latency to concurrency. Neither run estimates sustained capacity or GPU throughput.

[Raw baseline](../evidence/baseline.json) · [queue](../evidence/baseline-queue.csv) · [optimized](../evidence/optimized.json) · [queue](../evidence/optimized-queue.csv). SQL sampled approximately every five seconds. Subtract 2 and 52 prior successes respectively. The sampler stopped before the last completion in both runs. k6 independently verified every settlement. The [first harness](../evidence/harness-failure.json) and [clear attempt](../evidence/harness-clear.json) each lost 49 sessions. Login rotated the shared setup cookie. A fresh CookieJar per fictional user fixed the harness. No acceptance threshold changed.

## Reproduction on Windows PowerShell 7

Use the default local Compose project only. Python 3.12, Docker Desktop Linux with 12 logical CPUs and 8,014,446,592 bytes memory, PostgreSQL 17 Alpine default parameters, psycopg pool 1–18 per process, Redis 7.4 AOF, one Uvicorn process, one worker container, k6 1.3.0 limited to two CPUs and 512 MiB. The source machine also ran monitoring and occasional independent AI work. The two measurements used [this earlier application image](../evidence/load-image.txt) before the v2 trigger migration. The current harness isolates samples using a random wave identifier.

```powershell
$env:WORKER_CONCURRENCY='10'
docker compose up -d --no-deps worker
./scripts/wave.ps1 baseline
$env:WORKER_CONCURRENCY='25'
docker compose up -d --no-deps worker
./scripts/wave.ps1 optimized
```

First follow root setup. Allow the first run to finish before starting the second. The [runner](../../scripts/wave.ps1) writes to tmp/waves. [k6](../../tests/load.js) aborts for failed account setup and caps each scenario at six minutes. Targets are fixed to the local Compose network. Accounts are synthetic and remain in the assessment database for ledger inspection. Sessions expire. Stop this isolated stack after assessment and retain or retire its volumes according to the deployment runbook.

## Schema v2 confirmation

A [third measured wave](../evidence/v2-wave.json) using 25 threads with the v2 ledger triggers settled 50 of 50. The [run-specific sample](../evidence/v2-wave-queue.csv) reached zero waiting and zero active. Submit p95 rose to 1,129.51 ms while completion p95 measured 65.06 s. The original two-run comparison predates this change. Do not assume the latency improvement generalizes.

![k6 evidence](../evidence/performance.png)

## Profile B · local model

The [mug](../evidence/ai-e2e.jsonl) returned 202 in 472 ms. Analysis was observed at 2.505 s, review at 254.389 s and success at 288.560 s. The worker recorded 251.206 s of inference across three successes and a timeout, followed by review, a 30-second simulation and 2.388 s rendering. A 15-second H.264 video was downloaded. The [bottle](../evidence/ai-products.jsonl) completed at 130.991 s. The first headphones attempt failed during storyboard generation and immediately retried during provider cooldown. [Its hold was released](../evidence/ai-first-headphones-ledger.txt). The first three product journeys therefore had one terminal failure. These small, distinct inputs give no population failure estimate. [Resource samples](../evidence/ai-samples.csv) show GPU memory close to 4 GiB. Keep one AI slot. See [model operation](../ai.md) for subsequent tests and limitations.
