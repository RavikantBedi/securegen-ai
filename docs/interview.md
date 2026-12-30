# Interview walkthrough

## Five-minute demonstration

1. Register a fictional account. Point out the ten-credit ledger grant. Open Studio, choose Use sample, submit a template video and show the returned ID, queued or processing state and one reserved credit.
2. Close the tab. Show the [live dashboard](http://127.0.0.1:3000/d/studio/operations) and the worker log for that job. After the delay and encode, open History, play and download the MP4 and show one consumed credit. Cancel another order and check the released hold.
3. Show the [failed-job trace](evidence/trace.jsonl), [released credit](evidence/browser/released.png) and [second-user checks](evidence/browser/journey.json). A retry can repeat computation, but the database permits only one terminal effect.
4. Show [the real model flow](evidence/ai-playback.png). Allow extra time if generating live. A person reviews the draft. FFmpeg uses the photograph and approved headlines to render a template. The model has no billing or infrastructure authority.
5. Show the [incorrect-host drill](evidence/drill.json) and [load comparison](evidence/performance.png). Close with one finding and the [before](evidence/privileges-before.txt) and [after](evidence/privileges-after.txt) checks.

## Points to defend

**Why asynchronous processing?** The enhanced flow can take minutes and wait for review. An HTTP timeout should not erase an accepted order. PostgreSQL commits the order before 202. The publisher retries Redis delivery from committed rows. Redis pop precedes work. A lease and periodic republishing cover different interruption windows.

**Where can money go wrong?** Simultaneous submissions contend on an account lock. A unique owner-key pair distinguishes replay from a new request. Each job has one reservation and at most one consume or release. The database enforces the transition. Client-provided prices are disallowed. One of six simultaneous requests won the final credit. No successful result means no final debit.

**What can a browser agent see?** Everything intentionally delivered to that account, including fields, API route names, content, source assets and the displayed cost. Limits slow bulk access. The API checks session owner and role. Server-held model settings and infrastructure credentials are absent from assets. The shared database identity remains a privileged boundary. Separate roles and transaction-scoped RLS are priorities for public hosting.

**What failed?** A shared cookie jar invalidated 49 sessions twice in setup. Independent jars fixed it. With authentication corrected, 10 worker threads left 40 waiting and p95 completion at 153.02 s. At 25 threads it fell to 64.56 s. A separate v2 run recorded 65.06 s. Sleeping work scales differently from GPU inference, which stayed at one slot. The original headphones job exhausted provider retries, then hit an open circuit. It released the hold. New delivery now waits out the cooldown.

**Why did the alert work?** A working sign-up and API readiness say nothing about the Generate button. A real browser checks 202 and the resulting detail route. A local bad-route drill fired in 40.12 s. Worker heartbeats and a separate publisher heartbeat cover faults after acceptance. Notifications stay on this host.

**What would you change at scale?** First address open scanner findings, TLS, external paging, database roles and tested off-host backups. Split heavy media into private object storage with short owner-authorized downloads. Partition queues by workload, scale from oldest wait and measured resource headroom, and correlate charges to immutable settlement references. Require CI gates and human promotion approval. See GitHub Actions for current checks. A hosted deployment has not been demonstrated.
