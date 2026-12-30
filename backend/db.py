import json
import os
from datetime import UTC, datetime

import redis
from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool

env = os.getenv("APP_ENV", "assessment")
if env not in {"assessment", "development", "test"}:
    raise RuntimeError("Only private local environments are supported.")


def require_schema(c):
    """Reject pre-trigger installations, including v1 with a compatible jobs table."""
    state = c.execute("""
        select count(*) as guards from pg_trigger t
        join pg_proc p on p.oid=t.tgfoid
        where t.tgenabled in ('O','A') and (
          (t.tgrelid='public.users'::regclass and t.tgname='on_register' and p.prosecdef)
          or (t.tgrelid='public.jobs'::regclass and t.tgname='state_guard' and p.prosecdef)
          or (t.tgrelid='public.ledger'::regclass and t.tgname='ledger_guard')
        )
        """).fetchone()
    if not c.execute("""select 1 from pg_constraint where conrelid='public.jobs'::regclass
        and conname='jobs_mode_check' and position('template' in pg_get_constraintdef(oid))>0""").fetchone():
        raise RuntimeError("Apply SecureGen schema v3 before starting workers.")
    if state["guards"] != 3:
        raise RuntimeError("Credit triggers missing. Apply SecureGen schema v3.")


pool = ConnectionPool(
    os.environ["DATABASE_URL"],
    open=True,
    min_size=1,
    max_size=18,
    timeout=6,
    kwargs={
        "row_factory": dict_row,
        "connect_timeout": 4,
        "options": "-c statement_timeout=8000 -c timezone=UTC",
    },
    check=ConnectionPool.check_connection,
)
with pool.connection() as startup:
    require_schema(startup)

broker = redis.Redis.from_url(
    os.environ["REDIS_URL"],
    decode_responses=True,
    socket_timeout=4,
    socket_connect_timeout=2,
)


def log(service, event, **kwargs):
    print(
        json.dumps(
            dict(
                timestamp=datetime.now(UTC).isoformat(),
                service=service,
                environment=env,
                event=event,
                severity=kwargs.pop("severity", "INFO"),
                **kwargs,
            ),
            default=str,
        ),
        flush=True,
    )


def one(c, q, *args):
    return c.execute(q, args).fetchone()


def value(c, q, *args):
    return next(iter(one(c, q, *args).values()))


def counts(c, owner=None):
    result = dict.fromkeys(
        ["queued", "processing", "retrying", "failed", "succeeded", "review"], 0
    )
    for row in c.execute(
        "select status,count(*) n from jobs "
        + ("where owner=%s " if owner else "")
        + "group by status",
        (owner,) if owner else (),
    ):
        result[row["status"]] = row["n"]
    return result


def mismatches(c):
    return value(
        c,
        """select count(*) from balances b left join (
 select owner,count(*) filter(where status not in ('succeeded','failed')) pending,
 count(*) filter(where status='succeeded') done from jobs group by owner
 ) j using(owner) where b.reserved<>coalesce(j.pending,0) or b.consumed<>coalesce(j.done,0)
 or available<0 or reserved<0 or available+reserved+consumed<>funded""",
    )


def publish(c, *, job_id=None, prefix="queue:"):
    """Replay missing deliveries, optionally restricted to one job."""
    for row in c.execute(
        """update jobs set published_at=now() where id in (
 select id from jobs where status in ('queued','retrying') and (lease is null or lease<=now()) and (published_at is null or published_at<now()-interval '60 seconds')
 and (%s::uuid is null or id=%s)
 order by created_at limit 50 for update skip locked) returning id,mode""",
        (job_id, job_id),
    ):
        broker.zadd(
            prefix + row["mode"],
            {str(row["id"]): datetime.now().timestamp()},
            nx=True,
        )
