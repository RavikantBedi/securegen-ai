# Persistence and recovery

![Data ownership and relationships](data.svg)

PostgreSQL stores users, hashed session tokens, jobs, revisions, media bytes, ledger entries, state events and security events. The API uses Argon2id password hashes and an opaque random session credential. The job owner is derived from the session. Every user-facing lookup scopes the query to that owner before returning detail or media. Privileged operations check the server-side role. Media has no public bucket.

## Accounting

The submit transaction locks one account through `lock_account`, checks the unique owner and idempotency key, compares the request fingerprint, checks available funds, then inserts a job. A database trigger inserts a one-unit reserve. An initial grant comes from the account creation trigger. The worker locks the job, checks its attempt number and commits the final result with the state change. The state trigger consumes or releases the reservation in the same transaction.

Balances are derived from positive immutable ledger entries. Available equals grants minus reservations plus releases. Reserved equals reservations minus releases minus consumptions. Available plus reserved plus consumed must equal funded. A unique partial index permits one initial grant, another permits one reservation per job and a third allows one settlement of either kind. A composite foreign key binds each job entry to its owner. The dashboard checks aggregate pending and successful jobs against the ledger. This check detects mismatches but does not automatically issue financial adjustments.

## Worker semantics

![Job state transitions](states.svg)

The committed jobs table doubles as a transactional outbox. A one-second reconciliation loop selects up to 50 eligible rows with SKIP LOCKED, records publication time and adds job UUIDs to a Redis sorted set for each mode. A publish error rolls back that batch. Publication is retried after sixty seconds if the job is still queued. ZADD NX deduplicates pending IDs. There is no distributed transaction between Redis and PostgreSQL.

Workers use BZPOPMIN. Redis removes a message at delivery, before processing. A crash before claim relies on outbox replay. A conditional database update claims only queued or retrying work. Each execution receives a new attempt number and renews its 90-second lease every 20 seconds. A stale worker cannot settle a newer attempt. A crash after settlement leaves a terminal database row, so replay cannot charge again. Computation can repeat even when the business effect happens once.

Simulation sleeps thirty seconds per attempt. Template uses a separate queue and renderer, with the same delay before encoding, then validates every decoded frame. The v3 settlement trigger rejects a media success without bytes. Owner cancellation locks the order and transitions to failed with a cancelled stage. Only the first terminal transition settles the ledger. The renderer can finish in-flight computation after cancellation, but its output is discarded. AI creates a draft, pauses for review, then starts a second phase with the approved revision, simulation delay and template rendering. Each phase permits two worker attempts. The reconciliation service retries expired leases or releases exhausted jobs. All unfinished work expires one hour from creation, including review. Reconciliation itself needs PostgreSQL and a running process. Redis failure prevents new rate-limited submissions and delays queued work. Database failure prevents settlement and lease renewal. Restore connectivity and inspect reservation counts, job stages and worker health before retrying.

## Privileges and changes

The migration identity owns the schema. The application role can read the data needed by backend services. PostgreSQL triggers perform ledger and stage inserts under a fixed search path. Application credentials lack direct ledger writes, role updates and email updates. The API and workers share a trusted SQL identity. There is no per-user PostgreSQL RLS or protection from a fully compromised application server. Split roles, per-user policies and off-database media storage are deployment improvements.

Schema v2 moves ledger writes from application code into triggers. Drain and stop earlier writers before migrating. Upgrade API, workers and reconciler together. Never pair a v1 writer with v2 triggers. Returning to v1 would require a pre-upgrade backup and accounting review. Schema v3 adds the template mode and media settlement guard. Reapplying the current schema is exercised twice by `python -m backend.verify` after building the app image.

## Verification scope

See [v3 results](../evidence/v3/README.md) for current tests and the [upgrade procedure](../deployment/README.md) for compatibility.

The [v2 rerun](../evidence/backend-retest.txt) includes the startup check for required database triggers. All eleven tests passed. The disposable worker processed eleven simulations in 30.023–30.060 seconds each. Queue depth fell from eleven to zero and the mismatch count remained zero at both checkpoints. The test client emitted an HTTPX deprecation warning. Future dependency upgrades should migrate the test client to a supported transport.

[Schema v1 privileges](../evidence/privileges-before.txt) and [fresh v2 privileges](../evidence/privileges-after.txt) show the two excess grants removed. Reproduce the checks on a local database as follows.

```sql
select now(),
  has_column_privilege('securegen_app','users','email','UPDATE') email_update,
  has_table_privilege('securegen_app','ledger','INSERT') ledger_insert,
  has_column_privilege('securegen_app','users','role','UPDATE') role_update,
  has_table_privilege('securegen_app','ledger','DELETE') ledger_delete;
```

[Core test output](../evidence/backend-check.txt) records disposable PostgreSQL and Redis runs. Tests exercise real account and request concurrency, transaction rollback, duplicate delivery, lost queue entries, simulated lease expiry and repeated reconciliation. The lease and rollback cases use controlled database transactions. They do not physically power off a server. The harness starts a separate worker after confirming the Redis backlog and checks the final balances. See [the test source](../../backend/test_core.py) and [runner](../../backend/verify.py).
