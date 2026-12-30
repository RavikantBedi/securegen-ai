# A video is missing or late

Start with the job ID, request ID and time in UTC. A successful simulation has a receipt only. A successful template order has a private MP4. The reconciler removes stored media seven days after completion. A cancelled order has status `failed`, stage `cancelled` and one release. Do not resubmit on a customer's behalf.

## Inspect the queue

Open [Operations](http://127.0.0.1:3000/d/studio/operations) and [alerts](http://127.0.0.1:9090/alerts) on the local host, adjusting ports if needed. Use the same project name and `VERSION` as the deployment. The inbox records firing and resolved events locally. It cannot page an external operator.

| Signal | Meaning | First action |
|---|---|---|
| TemplateRendererOffline | The 20-second Redis heartbeat expired or its metric disappeared while the API scrape still worked, for 15 seconds. | Check the renderer process, encoder, Redis and schema compatibility. |
| TemplateDeliveryDelayed | The oldest unfinished order exceeded 120 seconds for 20 seconds. This includes queue and processing time. | Compare PostgreSQL pending work with the Redis ready count and inspect the oldest stage. |
| TemplateDeliveryFailed | A new terminal failure appeared in the five-minute window for at least ten seconds. Owner cancellations are excluded. | Trace worker attempts and confirm a release. |
| LedgerMismatch | An account's holds or consumes disagree with job state or its balance is invalid. | Pause submissions and follow the [incident procedure](incident.md). Preserve a database snapshot. |

```sh
docker compose ps
docker compose logs --since 10m --tail 80 renderer reconcile inbox
docker compose exec -T renderer ffmpeg -version
docker compose exec -T db psql -U postgres -d securegen -c "select id,request_id,status,stage,attempts,now()-created_at as age from jobs where mode='template' and finished_at is null order by created_at limit 10"
docker compose exec -T db psql -U postgres -d securegen -c "select j.id,j.status,j.stage,count(*) filter(where l.kind='reserve') as holds,count(*) filter(where l.kind='consume') as debits,count(*) filter(where l.kind='release') as releases from jobs j left join ledger l on j.id=l.job_id where j.mode='template' group by j.id order by j.created_at desc limit 10"
```

Keep logs and IDs private. Expect one hold per accepted job. A success has one debit, a failure or cancellation one release. An unfinished order has neither. The global mismatch check cannot prove every job's accounting.

## Recover without replaying charges

- **Queued with Redis empty.** Check `sg_reconciler_up` in Prometheus. A retry can spend five seconds in backoff. The outbox retries missing deliveries after 60 seconds. Restore the publisher or broker before considering a worker restart.
- **Ready jobs with no consumer.** After fixing an outage, run `docker compose up -d --no-deps --no-build --wait renderer` using the known-good tag. For a bad build, follow the [v3 rollback procedure](../deployment/README.md). Do not start an old image against a new schema.
- **Processing with no progress.** Inspect attempts, CPU, memory and temporary storage. Each renderer handles one job, with a two-CPU limit, 1 GiB memory limit and 256 MiB temporary filesystem. The job includes a 30-second delay before encoding. A lost 90-second lease can trigger a retry. The reconciler expires unfinished holds after one hour while it is running.
- **Backlog with healthy workers.** Template admission caps unfinished orders at 20. Check capacity before scaling. The heartbeat key is shared across replicas, so it shows whether any consumer is alive. Use `docker compose ps` for individual process state. Never flush the queue or modify the ledger to clear a graph.

Verify the oldest age and pending count decline, inspect one successful MP4 and confirm one settlement. With Google Chrome installed, set `PLAYWRIGHT_CHANNEL=chrome` in the shell environment and run `python tests/template_browser.py` on the isolated loopback stack. This creates fictional accounts and exercises an actual cancellation, replay, download and second-account denial.

## Repeatable checks

The first two commands use only a live Prometheus container and synthetic rule inputs. They validate rule timing and cancellation handling. They do not simulate a service outage.

```sh
docker compose exec -T prometheus promtool check config /etc/prometheus/prometheus.yml
docker compose exec -T prometheus promtool test rules /etc/prometheus/tests.yml
```

For a live drill, use a disposable assessment stack with one renderer and no pending jobs. Record the healthy dashboard, stop only `renderer` with `docker compose stop renderer`, and watch for TemplateRendererOffline in Prometheus and the inbox. Start the renderer again with `docker compose start renderer` even if the alert never appears. Confirm a fresh heartbeat, a resolved notification and a successful browser journey. Record actual wall-clock times separately from configured thresholds.
