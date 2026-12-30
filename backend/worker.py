"""At-least-once delivery with row locks and attempt fencing."""

import os
import signal
import time
from threading import Event, Thread
from uuid import UUID

from psycopg.types.json import Jsonb

from .db import broker, log, one, pool

stop = Event()


def claim(c, jid, mode):
    return one(
        c,
        """update jobs set status='processing',stage='validating_input',tries=tries+1,
 attempts=attempts+1, started_at=coalesce(started_at,now()), lease=now()+interval '90 seconds'
 where id=%s and mode=%s and status in ('queued','retrying') and (lease is null or lease<=now()) returning id,title,description,owner,request_id,mode,attempts,tries,settings,image,script,approved""",
        jid,
        mode,
    )


def settle(c, job, success=False, expired=False, video=None):
    j = one(
        c,
        "select status,attempts,fault,tries from jobs where id=%s for update",
        job["id"],
    )
    if (
        j["status"] in ("succeeded", "failed")
        or j["attempts"] != job["attempts"]
        or (not expired and j["status"] != "processing")
    ):
        return
    success = success and not j["fault"]
    status = (
        "succeeded"
        if success
        else ("failed" if expired or j["tries"] >= 2 else "retrying")
    )
    terminal = status != "retrying"
    result = ("Template MP4" if video else "Simulation complete") if success else None
    error = (
        None
        if success
        else (
            "Reservation expired. Submit again."
            if expired
            else "Generation interrupted. Check the provider and inputs before retrying."
        )
    )
    c.execute(
        """update jobs set status=%s,stage=%s,error=%s,result=%s,video=%s,
 lease=case when %s then null else now()+interval '5 seconds' end,published_at=null,
 finished_at=case when %s then now() end where id=%s""",
        (
            status,
            status,
            error,
            result,
            video if success else None,
            terminal,
            terminal,
            job["id"],
        ),
    )
    return status


def process(jid, mode):
    with pool.connection() as c:
        job = claim(c, UUID(jid), mode)
    if not job:
        return
    context = {
        "job_id": jid,
        "request_id": job["request_id"],
        "attempt": job["attempts"],
    }
    start = time.monotonic()

    def stage(name):
        with pool.connection() as c:
            if not c.execute(
                """update jobs set stage=%s where id=%s and status='processing' and attempts=%s""",
                (name, jid, job["attempts"]),
            ).rowcount:
                raise RuntimeError("stale")
        log("worker", "stage", status=name, **context)

    done = Event()

    def renew():
        while not done.wait(20):
            try:
                with pool.connection() as c:
                    c.execute(
                        "update jobs set lease=now()+interval '90 seconds' where id=%s and status='processing' and attempts=%s",
                        (jid, job["attempts"]),
                    )
            except Exception as e:  # noqa: BLE001 - isolate task failures and redact driver errors
                log("worker", "renew", error=type(e).__name__, **context)

    Thread(target=renew, daemon=True).start()
    try:
        if mode == "ai":
            from . import ai

            if not job["approved"]:
                draft = ai.generate(
                    dict(
                        title=job["title"],
                        description=job["description"],
                        **job["settings"],
                    ),
                    job["image"],
                    stage,
                )
                with pool.connection() as c:
                    c.execute(
                        """update jobs set script=%s,status='review',stage='review',lease=null,error=null
                where id=%s and status='processing' and attempts=%s""",
                        (Jsonb(draft), jid, job["attempts"]),
                    )
                log("worker", "review", **context)
                return
        stage("simulating_generation")
        # Interrupt the delay when the owner cancels or the lease is reclaimed.
        for _ in range(10):
            time.sleep(3)
            with pool.connection() as c:
                if not one(
                    c,
                    "select 1 from jobs where id=%s and status='processing' and attempts=%s",
                    jid,
                    job["attempts"],
                ):
                    log("worker", "superseded", **context)
                    return
        video = None
        if mode == "template":
            from .template import render

            stage("rendering_video")
            video = render(
                job["title"], job["description"], job["settings"], job["image"]
            )
        elif mode == "ai":
            stage("rendering_video")
            video = ai.render(job["script"], job["image"], job["settings"]["aspect"])
        if mode != "simulation" and not video:
            raise ValueError("empty video")
        with pool.connection() as c:
            status = settle(c, job, True, video=video)
    except Exception as e:  # noqa: BLE001 - isolate task failures and redact driver errors
        log(
            "worker",
            "failed_attempt",
            error=type(e).__name__,
            severity="ERROR",
            **context,
        )
        with pool.connection() as c:
            status = settle(c, job)
    finally:
        done.set()
    log("worker", "finish", status=status, duration=time.monotonic() - start, **context)


def run(mode="simulation", concurrency=5):
    signal.signal(signal.SIGTERM, lambda *_: stop.set())
    signal.signal(signal.SIGINT, lambda *_: stop.set())

    def consume():
        while not stop.is_set():
            try:
                item = broker.bzpopmin("queue:" + mode, timeout=2)
                if item:
                    process(item[1], mode)
            except Exception as e:  # noqa: BLE001 - isolate task failures and redact driver errors
                log("worker", "consume", severity="ERROR", error=type(e).__name__)
                stop.wait(2)

    threads = [Thread(target=consume) for _ in range(concurrency)]
    for t in threads:
        t.start()
    while not stop.is_set() and all(t.is_alive() for t in threads):
        try:
            broker.set("heartbeat:" + mode, "1", ex=20)
        except Exception as e:  # noqa: BLE001 - isolate task failures and redact driver errors
            log("worker", "heartbeat", error=type(e).__name__)
        stop.wait(5)
    for t in threads:
        t.join()


if __name__ == "__main__":
    run(concurrency=max(1, min(64, int(os.getenv("WORKER_CONCURRENCY", "5")))))
