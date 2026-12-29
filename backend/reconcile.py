import time

from .db import broker, log, pool, publish
from .worker import settle


def recover(c):
    for job in c.execute("""select id,owner,attempts,request_id,created_at<now()-interval '1 hour' expired from jobs
 where status not in ('succeeded','failed') and (created_at<now()-interval '1 hour'
 or (status='processing' and lease<now())) limit 50 for update skip locked"""):
        status = settle(c, job, expired=job["expired"])
        log(
            "reconcile",
            "recovered",
            status=status,
            job_id=job["id"],
            request_id=job["request_id"],
        )
    c.execute("delete from sessions where expires<now()")
    c.execute(
        "update jobs set video=null,image=null where finished_at<now()-interval '7 days' and (video is not null or image is not null)"
    )


if __name__ == "__main__":
    while True:
        try:
            with pool.connection() as c:
                recover(c)
            with pool.connection() as c:
                publish(c)
            broker.set("heartbeat:reconcile", "1", ex=20)
        except Exception as e:  # noqa: BLE001 - isolate task failures and redact driver errors
            log("reconcile", "outbox", severity="ERROR", error=type(e).__name__)
        time.sleep(1)
