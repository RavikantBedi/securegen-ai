import base64
import hashlib
import json
import os
import re
import secrets
import time
from threading import BoundedSemaphore
from typing import Literal
from uuid import UUID, uuid4

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from email_validator import EmailNotValidError, validate_email
from fastapi import Depends, FastAPI, Header, HTTPException, Query, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from prometheus_client import (
    CONTENT_TYPE_LATEST,
    Counter,
    Gauge,
    Histogram,
    generate_latest,
)
from psycopg.types.json import Jsonb
from pydantic import BaseModel, ConfigDict, Field, field_validator

from .db import broker, counts, log, mismatches, one, pool, require_schema, value

app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
ai_enabled = os.getenv("AI_ENABLED", "false").lower() == "true"
ph = PasswordHasher(memory_cost=19456, time_cost=3, parallelism=1)
dummy = ph.hash(secrets.token_urlsafe())
slots = BoundedSemaphore(4)
requests = Counter("sg_requests_total", "Requests", ["method", "code"])
latency = Histogram("sg_latency_seconds", "API latency")
security = Counter("sg_security_total", "Security events", ["event"])
for event in ("denied", "auth", "limited"):
    security.labels(event)
jobs = Gauge("sg_jobs", "Jobs", ["status"])
queue = Gauge("sg_queue_depth", "Redis ready queue", ["mode"])
up = Gauge("sg_worker_up", "Worker heartbeat", ["mode"])
reconciler_up = Gauge("sg_reconciler_up", "Successful outbox loop in past 20 seconds")
Gauge("sg_ai_enabled", "Local AI configuration").set(int(ai_enabled))
stats = {
    key: Gauge("sg_" + key, key)
    for key in (
        "job_duration_seconds_sum",
        "job_duration_seconds_count",
        "attempts_total",
        "retries_total",
        "mismatches",
        "reservations",
        "template_pending",
        "template_oldest_seconds",
        "template_failed",
        "cancelled",
    )
}


def digest(token):
    return hashlib.sha256(token.encode()).hexdigest()


def record(event, rid):
    security.labels(event).inc()
    with pool.connection() as c:
        c.execute("insert into security(event,request_id) values(%s,%s)", (event, rid))


@app.middleware("http")
async def observe(request: Request, call_next):
    from starlette.concurrency import run_in_threadpool

    start = time.monotonic()
    request.state.rid = uuid4().hex
    origin = request.headers.get("origin")
    expected = (
        request.headers.get("x-forwarded-proto", "http")
        + "://"
        + request.headers.get("host", "")
    )
    err = None
    try:
        if request.method == "POST" and (
            (origin and origin != expected)
            or request.headers.get("sec-fetch-site") == "cross-site"
        ):
            response = JSONResponse({"detail": "Origin rejected"}, 403)
        elif (
            request.method == "POST"
            and request.headers.get("content-type", "").split(";")[0]
            != "application/json"
        ):
            response = JSONResponse({"detail": "Send application/json"}, 415)
        else:
            response = await call_next(request)
        event = {401: "auth", 403: "denied", 429: "limited"}.get(response.status_code)
        if response.status_code == 404 and getattr(
            request.state, "ownership_miss", False
        ):
            event = "denied"
        if event:
            await run_in_threadpool(record, event, request.state.rid)
    except Exception as e:  # noqa: BLE001 - isolate task failures and redact driver errors
        response = JSONResponse(
            {"detail": "Temporarily unavailable. Retry shortly."}, 503
        )
        err = type(e).__name__
    response.headers["X-Request-ID"] = request.state.rid
    response.headers["Cache-Control"] = "private, no-store"
    if request.url.path.startswith("/api/"):
        elapsed = time.monotonic() - start
        requests.labels(
            request.method if request.method in ("GET", "POST") else "OTHER",
            str(response.status_code),
        ).inc()
        latency.observe(elapsed)
        log(
            "api",
            "request",
            request_id=request.state.rid,
            status=response.status_code,
            route=getattr(request.scope.get("route"), "path", "unknown"),
            duration=elapsed,
            error=err,
            job_id=getattr(request.state, "job_id", None),
            severity="ERROR" if response.status_code >= 500 else "INFO",
        )
    return response


@app.exception_handler(RequestValidationError)
async def invalid(request, exc):
    return JSONResponse({"detail": "Check your inputs and request format."}, 422)


@app.get("/health/live")
def live():
    return {"status": "ok"}


@app.get("/health/ready")
def ready():
    with pool.connection() as c:
        require_schema(c)
    broker.ping()
    return live()


def media_stats(c):
    return one(
        c,
        """select
        count(*) filter(where mode='template' and finished_at is null) template_pending,
        coalesce(extract(epoch from now()-min(created_at) filter(where mode='template' and finished_at is null)),0)::int template_oldest_seconds,
        count(*) filter(where mode='template' and status='failed' and stage<>'cancelled') template_failed,
        count(*) filter(where stage='cancelled') cancelled from jobs""",
    )


def availability():
    return {
        "renderer_ok": bool(broker.exists("heartbeat:template")),
        "reconciler_ok": bool(broker.exists("heartbeat:reconcile")),
    }


@app.get("/metrics")
def metrics():
    with pool.connection() as c:
        reconciler_up.set(broker.exists("heartbeat:reconcile"))
        for k, v in counts(c).items():
            jobs.labels(k).set(v)
        for mode in ("simulation", "ai", "template"):
            queue.labels(mode).set(broker.zcard("queue:" + mode))
            up.labels(mode).set(broker.exists("heartbeat:" + mode))
        stats["mismatches"].set(mismatches(c))
        row = one(
            c,
            """select coalesce(sum(extract(epoch from finished_at-created_at)),0) job_duration_seconds_sum,
 count(finished_at) job_duration_seconds_count,coalesce(sum(attempts),0) attempts_total,
 coalesce(sum(greatest(attempts-1-approved::int,0)),0) retries_total,
 count(*) filter(where finished_at is null) reservations from jobs""",
        )
        row.update(media_stats(c))
        for k, v in row.items():
            stats[k].set(v)
    return Response(generate_latest(), headers={"Content-Type": CONTENT_TYPE_LATEST})


class Credentials(BaseModel):
    model_config = ConfigDict(extra="forbid")
    email: str = Field(max_length=254)
    password: str = Field(min_length=10, max_length=128)

    @field_validator("email")
    @classmethod
    def valid(cls, v):
        try:
            return validate_email(
                v.strip(), test_environment=True, check_deliverability=False
            ).normalized.lower()
        except EmailNotValidError:
            raise ValueError("Invalid email") from None


def limit(key, n):
    # One atomic fixed window, including on Redis 6.2 without EXPIRE NX.
    count = broker.eval(
        """local n = redis.call('INCR', KEYS[1])
           if n == 1 then redis.call('EXPIRE', KEYS[1], 60) end
           return n""",
        1,
        key,
    )
    if count > n:
        raise HTTPException(429, "Rate limit reached. Try again in a minute.")


def throttle(request):
    limit(
        "auth:"
        + request.url.path
        + ":"
        + request.headers.get("x-forwarded-for", request.client.host),
        80,
    )


@app.post("/api/register", status_code=201)
def register(body: Credentials, request: Request):
    throttle(request)
    with slots:
        hashed = ph.hash(body.password)
    with pool.connection() as c:
        row = one(
            c,
            "insert into users(email,password_hash) values(%s,%s) on conflict do nothing returning id",
            body.email,
            hashed,
        )
        if not row:
            raise HTTPException(409, "Account unavailable. Try signing in.")
    return live()


@app.post("/api/login")
def login(body: Credentials, request: Request, response: Response):
    throttle(request)
    with pool.connection() as c:
        user = one(c, "select id,password_hash from users where email=%s", body.email)
    try:
        with slots:
            ph.verify(user["password_hash"] if user else dummy, body.password)
    except VerifyMismatchError:
        raise HTTPException(401, "Email or password incorrect") from None
    if not user:
        raise HTTPException(401, "Email or password incorrect")
    token = secrets.token_urlsafe(32)
    with pool.connection() as c:
        c.execute(
            "delete from sessions where digest=%s",
            (digest(request.cookies.get("sg", "")),),
        )
        c.execute(
            "insert into sessions values(%s,%s,now()+interval '8 hours')",
            (digest(token), user["id"]),
        )
    response.set_cookie(
        "sg",
        token,
        httponly=True,
        samesite="strict",
        secure=request.headers.get("x-forwarded-proto", "http") == "https",
        max_age=28800,
    )
    return live()


@app.post("/api/logout")
def logout(request: Request, response: Response):
    with pool.connection() as c:
        c.execute(
            "delete from sessions where digest=%s",
            (digest(request.cookies.get("sg", "")),),
        )
    response.delete_cookie("sg")
    return live()


def current(request: Request):
    with pool.connection() as c:
        user = one(
            c,
            "select u.id,u.email,u.role from users u join sessions s on s.owner=u.id where s.digest=%s and s.expires>now()",
            digest(request.cookies.get("sg", "")),
        )
    if not user:
        raise HTTPException(401, "Please sign in.")
    return user


authenticated = Depends(current)
key_header = Header()


@app.get("/api/me")
def me(user=authenticated):
    with pool.connection() as c:
        return {
            **user,
            **one(
                c,
                "select available,reserved,consumed,funded from balances where owner=%s",
                user["id"],
            ),
            "counts": counts(c, user["id"]),
            "ai_enabled": ai_enabled,
            **availability(),
        }


class Settings(BaseModel):
    model_config = ConfigDict(
        extra="forbid", str_strip_whitespace=True, str_max_length=150
    )
    audience: str = "General"
    language: Literal["English", "Hindi", "Hinglish"] = "English"
    duration: Literal[15, 30] = 15
    tone: str = "Premium"
    objective: str = "Awareness"
    cta: str = "Learn more"
    platform: str = "Social media"
    aspect: Literal["16:9", "9:16", "1:1"] = "16:9"


class Generation(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    title: str = Field(min_length=1, max_length=100)
    description: str = Field(min_length=1, max_length=800)
    mode: Literal["simulation", "ai", "template"] = "simulation"
    settings: Settings = Field(default_factory=Settings)
    image: str | None = Field(None, max_length=7100000)


def submit(request, user, key, body, image, retry=None):
    owner = user["id"]
    limit("submit:" + str(owner), 20)
    fingerprint = digest(json.dumps([body.model_dump(), str(retry)], sort_keys=True))
    with pool.connection() as c:
        c.execute("select lock_account(%s)", (owner,))
        job = one(
            c,
            "select id,status,fingerprint from jobs where owner=%s and idem=%s",
            owner,
            key,
        )
        if job:
            if job["fingerprint"] != fingerprint:
                raise HTTPException(
                    409, "Use a fresh idempotency key for changed inputs."
                )
        else:
            if value(c, "select available from balances where owner=%s", owner) < 1:
                raise HTTPException(409, "No available credits.")
            if body.mode == "ai":
                if not ai_enabled:
                    raise HTTPException(503, "Local AI is disabled.")
                c.execute("select pg_advisory_xact_lock(92194)")
                if (
                    value(
                        c,
                        "select count(*) from jobs where mode='ai' and finished_at is null",
                    )
                    >= 8
                ):
                    raise HTTPException(429, "Local AI queue full. Try later.")
            if body.mode == "template":
                # Serialize admission, not execution. Reserve nothing on overload.
                c.execute("select pg_advisory_xact_lock(92195)")
                if (
                    value(
                        c,
                        "select count(*) from jobs where mode='template' and finished_at is null",
                    )
                    >= 20
                ):
                    raise HTTPException(429, "Render queue full. Try again later.")
            job = one(
                c,
                """insert into jobs(owner,idem,fingerprint,request_id,title,description,mode,settings,image)
        values(%s,%s,%s,%s,%s,%s,%s,%s,%s) returning id,status""",
                owner,
                key,
                fingerprint,
                request.state.rid,
                body.title,
                body.description,
                body.mode,
                Jsonb(body.settings.model_dump()),
                image,
            )
    request.state.job_id = job["id"]
    return {
        "job_id": job["id"],
        "status": job["status"],
        "status_url": f"/api/jobs/{job['id']}",
        "credits_reserved": int(job["status"] not in ("failed", "succeeded")),
    }


@app.post("/api/generate", status_code=202)
def generate(
    request: Request,
    body: Generation,
    idempotency_key: UUID = key_header,
    user=authenticated,
):
    image = None
    if body.mode == "template":
        fields = ((body.title, 40), (body.description, 120), (body.settings.cta, 28))
        if body.settings.language != "English" or any(
            not text
            or len(text) > maximum
            or not text.isascii()
            or not text.isprintable()
            for text, maximum in fields
        ):
            raise HTTPException(
                422,
                "Use English text with standard printable characters. Limit title to 40, description to 120 and CTA to 28.",
            )
    if body.mode in ("ai", "template"):
        if body.mode == "ai" and not ai_enabled:
            raise HTTPException(503, "Local AI is disabled.")
        from .ai import normalize_image

        try:
            with slots:
                image = normalize_image(
                    base64.b64decode(body.image or "", validate=True)
                )
        except ValueError:
            raise HTTPException(422, "Use a supported product image.") from None
    elif body.image:
        raise HTTPException(422, "Choose a video mode to upload an image.")
    return submit(request, user, idempotency_key, body, image)


fields = "id,title,description,mode,status,stage,created_at,started_at,finished_at,attempts,error,result,settings"


class OwnershipMiss(Exception):
    pass


@app.exception_handler(OwnershipMiss)
async def ownership_miss(request: Request, exc: OwnershipMiss):
    request.state.ownership_miss = True
    return JSONResponse({"detail": "Job unavailable."}, 404)


def owned(c, user, jid, columns=fields):
    row = one(
        c, "select " + columns + " from jobs where id=%s and owner=%s", jid, user["id"]
    )
    if not row:
        raise OwnershipMiss
    return row


class ChallengeReply(BaseModel):
    answer: int = Field(ge=0, le=20)


@app.post("/api/history-check")
def history_check(reply: ChallengeReply, user=authenticated):
    owner = str(user["id"])
    limit("answers:" + owner, 3)
    expected = broker.getdel("question:" + owner)
    if expected is None or expected != str(reply.answer):
        raise HTTPException(403, "Retry the check from history.")
    broker.set("pass:" + owner, "1", ex=30)
    return {"verified": True}


@app.get("/api/jobs")
def history(
    page: int = Query(1, ge=1, le=1000000), status: str = "", user=authenticated
):
    owner = str(user["id"])
    try:
        limit("history:" + owner, 30)
    except HTTPException:
        if not broker.getdel("pass:" + owner):
            x, y = secrets.randbelow(9) + 1, secrets.randbelow(9) + 1
            broker.set("question:" + owner, x + y, ex=60)
            return JSONResponse({"challenge": [x, y]}, status_code=429)
    params = (user["id"], status, status)
    clause = " from jobs where owner=%s and (%s='' or status=%s)"
    with pool.connection() as c:
        return {
            "items": c.execute(
                "select "
                + fields
                + clause
                + " order by created_at desc limit 10 offset %s",
                (*params, (page - 1) * 10),
            ).fetchall(),
            "total": value(c, "select count(*)" + clause, *params),
        }


@app.get("/api/jobs/{id}")
def detail(id: UUID, user=authenticated):
    with pool.connection() as c:
        job = owned(
            c,
            user,
            id,
            fields
            + ",request_id,script,(video is not null and status='succeeded') has_video",
        )
        job["events"] = c.execute(
            "select stage,attempt,created_at from events where job_id=%s order by id",
            (id,),
        ).fetchall()
        return job


@app.get("/api/jobs/{id}/video")
def video(id: UUID, request: Request, user=authenticated):
    with pool.connection() as c:
        job = owned(c, user, id, "status,video")
    data = job["video"]
    if job["status"] != "succeeded" or not data:
        raise HTTPException(404, "Video unavailable.")
    headers = {
        "Content-Disposition": f'inline; filename="securegen-{id}.mp4"',
        "Accept-Ranges": "bytes",
    }
    # Browsers may issue a single byte range to seek in an authenticated MP4.
    requested = request.headers.get("range")
    if requested and not request.headers.get("if-range"):
        size = len(data)
        match = re.fullmatch(r"bytes=([0-9]{0,15})-([0-9]{0,15})", requested)
        if not match or not any(match.groups()):
            return Response(
                status_code=416, headers={"Content-Range": f"bytes */{size}"}
            )
        left, right = match.groups()
        start = int(left) if left else max(0, size - int(right))
        end = min(int(right), size - 1) if left and right else size - 1
        if start > end:
            return Response(
                status_code=416, headers={"Content-Range": f"bytes */{size}"}
            )
        headers["Content-Range"] = f"bytes {start}-{end}/{size}"
        return Response(
            data[start : end + 1],
            status_code=206,
            media_type="video/mp4",
            headers=headers,
        )
    return Response(data, media_type="video/mp4", headers=headers)


@app.post("/api/jobs/{id}/cancel")
def cancel(request: Request, id: UUID, user=authenticated):
    request.state.job_id = id
    with pool.connection() as c:
        # A concurrent settlement wins or loses the same row lock. The trigger
        # releases the reservation in this transaction, and only on transition.
        job = one(
            c,
            "select status,stage from jobs where id=%s and owner=%s for update",
            id,
            user["id"],
        )
        if not job:
            raise OwnershipMiss
        if job["stage"] != "cancelled":
            if job["status"] in ("succeeded", "failed"):
                raise HTTPException(
                    409, "Job already finished. Refresh to see the result."
                )
            c.execute(
                """update jobs set status='failed',stage='cancelled',lease=null,
                finished_at=now(),error='Cancelled by you. Credit released.'
                where id=%s and owner=%s""",
                (id, user["id"]),
            )
    return {"job_id": id, "status": "failed", "stage": "cancelled"}


class Approval(BaseModel):
    script: dict


@app.post("/api/jobs/{id}/approve")
def approve(id: UUID, body: Approval, user=authenticated):
    from .ai import validate_draft

    with pool.connection() as c:
        job = owned(c, user, id, "status,settings")
        if job["status"] != "review":
            raise HTTPException(409, "No draft awaiting approval.")
        try:
            draft = validate_draft(body.script)
            if draft["storyboard"]["duration_seconds"] != job["settings"]["duration"]:
                raise ValueError()
        except ValueError:
            raise HTTPException(
                422, "Check script, scene lengths and total duration."
            ) from None
        if not c.execute(
            """update jobs set script=%s,status='queued',stage='queued',approved=true,
    published_at=null,tries=0 where id=%s and status='review'""",
            (Jsonb(draft), id),
        ).rowcount:
            raise HTTPException(409, "Already reviewed.")
        c.execute(
            "insert into revisions(job_id,script) values(%s,%s)", (id, Jsonb(draft))
        )
    return {"job_id": id, "status": "queued"}


@app.post("/api/jobs/{id}/retry", status_code=202)
def retry(
    request: Request, id: UUID, idempotency_key: UUID = key_header, user=authenticated
):
    with pool.connection() as c:
        job = owned(c, user, id, "status,mode,title,description,settings,image")
    if job.pop("status") != "failed":
        raise HTTPException(409, "Only failed jobs can be retried.")
    image = job.pop("image")
    if job["mode"] != "simulation" and not image:
        raise HTTPException(410, "Upload your image again.")
    return submit(request, user, idempotency_key, Generation(**job), image, id)


@app.get("/api/credits/history")
def credits(page: int = Query(1, ge=1, le=1000000), user=authenticated):
    with pool.connection() as c:
        return {
            "items": c.execute(
                "select id,job_id,kind,amount,created_at from ledger where owner=%s order by id desc limit 10 offset %s",
                (user["id"], (page - 1) * 10),
            ).fetchall(),
            "total": value(c, "select count(*) from ledger where owner=%s", user["id"]),
        }


@app.get("/api/admin")
def admin(user=authenticated):
    if user["role"] != "admin":
        raise HTTPException(403, "Administrator access required.")
    with pool.connection() as c:
        return {
            "users": value(c, "select count(*) from users"),
            "jobs": value(c, "select count(*) from jobs"),
            "counts": counts(c),
            "queue": sum(
                broker.zcard("queue:" + mode)
                for mode in ("simulation", "ai", "template")
            ),
            **availability(),
            **media_stats(c),
            "worker_ok": bool(broker.exists("heartbeat:simulation")),
            "mismatches": mismatches(c),
            "failures": c.execute(
                "select id,error from jobs where status='failed' and stage<>'cancelled' order by finished_at desc limit 10"
            ).fetchall(),
            "security": c.execute(
                "select event,created_at from security order by id desc limit 10"
            ).fetchall(),
        }
