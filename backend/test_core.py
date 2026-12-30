"""Real PostgreSQL and Redis tests. Run only in an assessment Compose project."""

import secrets
from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4

import psycopg
import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from .db import broker, env, one, pool, publish, value
from .main import Generation, app
from .reconcile import recover
from .worker import claim, settle

pytestmark = pytest.mark.skipif(
    env != "assessment", reason="Synthetic assessment accounts only"
)
brief = {"title": "Fictional notebook", "description": "Blue cover"}


def register():
    client = TestClient(app)
    body = {
        "email": f"fictional-{uuid4().hex}@example.test",
        "password": secrets.token_urlsafe(),
    }
    assert client.post("/api/register", json=body).status_code == 201
    assert client.post("/api/login", json=body).status_code == 200
    return client


def send(client, key, **extra):
    return client.post(
        "/api/generate", json={**brief, **extra}, headers={"Idempotency-Key": str(key)}
    )


@pytest.mark.parametrize(
    "change",
    [
        {"title": " "},
        {"mode": "unsupported"},
        {"settings": {"duration": -1}},
        {"cost": 0},
    ],
)
def test_invalid_input(change):
    with pytest.raises(ValidationError):
        Generation(**{**brief, **change})


def test_privileges():
    with pool.connection() as c:
        assert value(c, "select current_user") == "securegen_app"
        for table, permission in [
            ("ledger", "DELETE"),
            ("ledger", "INSERT"),
            ("ledger", "UPDATE"),
            ("users", "UPDATE"),
            ("events", "INSERT"),
        ]:
            assert not value(c, "select has_table_privilege(%s,%s)", table, permission)
        for column in ("email", "role"):
            assert not value(
                c, "select has_column_privilege('users',%s,'UPDATE')", column
            )


@pytest.fixture
def transaction():
    with pool.connection() as c, c.transaction(force_rollback=True):
        uid = value(
            c,
            "insert into users(email,password_hash) values(%s,%s) returning id",
            f"{uuid4()}@example.test",
            secrets.token_hex(),
        )
        jid = value(
            c,
            """insert into jobs(owner,idem,fingerprint,request_id,title,description,mode,settings)
    values(%s,gen_random_uuid(),'test','test','test','test','simulation','{}') returning id""",
            uid,
        )
        yield c, uid, jid


def check(c, uid, expected):
    balances = one(
        c, "select available,reserved,consumed from balances where owner=%s", uid
    )
    print("Fictional account", balances)
    assert tuple(balances.values()) == expected


def test_outbox_on_redis_loss_and_db_rollback(transaction):
    c, uid, jid = transaction
    prefix = f"test:{jid}:"
    key = prefix + "simulation"

    # Redis accepted the item, then Postgres lost the publisher transaction.
    with c.transaction(force_rollback=True):
        publish(c, job_id=jid, prefix=prefix)
    assert value(c, "select published_at is null from jobs where id=%s", jid)
    publish(c, job_id=jid, prefix=prefix)
    assert broker.zcard(key) == 1
    assert broker.zpopmin(key)[0][0] == str(jid)
    # A pop before the claim can strand an item until the outbox timer expires.
    publish(c, job_id=jid, prefix=prefix)
    assert broker.zcard(key) == 0
    c.execute(
        "update jobs set published_at=now()-interval '61 seconds' where id=%s", (jid,)
    )
    publish(c, job_id=jid, prefix=prefix)
    assert broker.zpopmin(key)[0][0] == str(jid)
    check(c, uid, (9, 1, 0))


def test_lost_ack_and_duplicate_delivery(transaction):
    c, uid, jid = transaction
    check(c, uid, (9, 1, 0))
    current = claim(c, jid, "simulation")
    assert claim(c, jid, "simulation") is None
    # A process can disappear before its transaction commits.
    with c.transaction(force_rollback=True):
        assert settle(c, current, True) == "succeeded"
        check(c, uid, (9, 0, 1))
    check(c, uid, (9, 1, 0))
    assert settle(c, current, True) == "succeeded"
    assert settle(c, current, True) is None
    assert claim(c, jid, "simulation") is None
    check(c, uid, (9, 0, 1))
    with pytest.raises(psycopg.errors.RaiseException), c.transaction():
        c.execute(
            "update jobs set status='queued',finished_at=null where id=%s", (jid,)
        )


def test_lease_recovery_and_fencing(transaction):
    c, uid, jid = transaction
    stale = claim(c, jid, "simulation")
    c.execute("update jobs set lease=now()-interval '1 second' where id=%s", (jid,))
    recover(c)
    assert value(c, "select status from jobs where id=%s", jid) == "retrying"
    assert claim(c, jid, "simulation") is None
    publish(c, job_id=jid)
    assert value(c, "select published_at is null from jobs where id=%s", jid)
    c.execute("update jobs set lease=now()-interval '1 second' where id=%s", (jid,))
    current = claim(c, jid, "simulation")
    assert settle(c, stale, True) is None
    check(c, uid, (9, 1, 0))
    assert settle(c, current) == "failed"
    assert settle(c, current, True) is None
    check(c, uid, (10, 0, 0))


def test_abandoned_reservation(transaction):
    c, uid, jid = transaction
    c.execute("update jobs set created_at=now()-interval '2 hours' where id=%s", (jid,))
    recover(c)
    recover(c)
    assert value(c, "select status from jobs where id=%s", jid) == "failed"
    check(c, uid, (10, 0, 0))


def test_isolation_and_idempotency():
    a, b = register(), register()
    key = uuid4()
    with ThreadPoolExecutor(6) as ex:
        responses = list(ex.map(lambda _: send(a, key), range(6)))
    assert all(r.status_code == 202 for r in responses)
    assert len({r.json()["job_id"] for r in responses}) == 1
    assert send(a, key, title="different").status_code == 409
    path = responses[0].json()["status_url"]
    assert a.get(path).status_code == 200
    miss = b.get(path)
    assert miss.status_code == b.get(path + "/video").status_code == 404
    with pool.connection() as c:
        assert (
            value(
                c,
                "select event from security where request_id=%s",
                miss.headers["x-request-id"],
            )
            == "denied"
        )
    assert (
        b.post(
            path + "/retry", json={}, headers={"Idempotency-Key": str(uuid4())}
        ).status_code
        == 404
    )
    assert b.get("/api/admin").status_code == 403
    assert b.get("/api/jobs").json()["total"] == 0
    assert a.get("/api/credits/history").json()["total"] == 2
    assert a.get("/api/me").json()["available"] == 9
    assert (
        a.post(
            "/api/logout", json={}, headers={"Origin": "https://wrong.invalid"}
        ).status_code
        == 403
    )
    token = a.cookies.get("sg")
    assert a.post("/api/logout", json={}).status_code == 200
    a.cookies.set("sg", token)
    assert a.get(path).status_code == 401


def test_concurrent_last_credit():
    a = register()
    for _ in range(9):
        assert send(a, uuid4()).status_code == 202
    assert a.get("/api/me").json()["available"] == 1
    with ThreadPoolExecutor(6) as ex:
        responses = list(ex.map(lambda _: send(a, uuid4()), range(6)))
    codes = sorted(r.status_code for r in responses)
    print("Concurrent last-credit results", codes)
    assert codes == [202] + [409] * 5
    me = a.get("/api/me").json()
    assert me["reserved"] + me["consumed"] == 10 and me["available"] == 0
    assert a.get("/api/jobs").json()["total"] == 10


def test_missing_media_cannot_consume_credit(transaction):
    c, uid, jid = transaction
    c.execute("update jobs set mode='template' where id=%s", (jid,))
    job = claim(c, jid, "template")
    with (
        pytest.raises(psycopg.errors.RaiseException, match="Missing video"),
        c.transaction(),
    ):
        settle(c, job, True)
    check(c, uid, (9, 1, 0))
    assert settle(c, job) == "retrying"
    check(c, uid, (9, 1, 0))


def test_cancellation_fences_inflight_attempt(transaction):
    c, uid, jid = transaction
    job = claim(c, jid, "simulation")
    c.execute(
        "update jobs set status='failed',stage='cancelled',finished_at=now() where id=%s",
        (jid,),
    )
    assert settle(c, job, True) is None
    assert claim(c, jid, "simulation") is None
    check(c, uid, (10, 0, 0))
    assert value(c, "select count(*) from ledger where job_id=%s", jid) == 2
