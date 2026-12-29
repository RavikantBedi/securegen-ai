"""Fresh disposable DB, Redis and workers. Requires built app image."""

import os
import secrets
import subprocess
from datetime import UTC, datetime
from pathlib import Path


def run():
    env = os.environ.copy()
    for key in ["CHECK_DATABASE", "CHECK_APP", "CHECK_QUEUE"]:
        env[key] = secrets.token_hex(24)
    project = "sg-check-" + secrets.token_hex(6)
    base = [
        "docker",
        "compose",
        "-f",
        str(Path(__file__).with_name("isolation.yaml")),
        "-p",
        project,
    ]

    def compose(*args):
        subprocess.run([*base, *args], env=env, check=True, timeout=120)

    print(datetime.now(UTC), project, flush=True)
    try:
        compose("up", "--wait", "db", "redis")
        compose("run", "--rm", "migrate")
        compose("run", "--rm", "migrate")
        compose("run", "--rm", "test")
        compose("up", "-d", "reconcile")
        compose("run", "--rm", "test", "python", "-m", "backend.verify", "queued")
        compose("up", "-d", "worker")
        compose("run", "--rm", "test", "python", "-m", "backend.verify", "succeeded")
    finally:
        compose("down", "--timeout", "5")


def verify(expected):
    import time

    from .db import broker, counts, mismatches, pool

    deadline = time.monotonic() + 65
    while True:
        with pool.connection() as c:
            statuses = counts(c)
            depth = broker.zcard("queue:simulation")
            if statuses[expected] == 11 and depth == (
                11 if expected == "queued" else 0
            ):
                print(
                    datetime.now(UTC),
                    statuses,
                    "Redis",
                    depth,
                    "mismatches",
                    mismatches(c),
                )
                assert mismatches(c) == 0
                rows = c.execute(
                    "select available,reserved,consumed from balances order by available"
                ).fetchall()
                print(rows)
                assert [r["available"] for r in rows] == [0, 9, 10]
                if expected == "succeeded":
                    durations = [
                        float(r["seconds"])
                        for r in c.execute(
                            "select extract(epoch from finished_at-started_at) seconds from jobs"
                        )
                    ]
                    print("Processing durations in seconds", durations)
                    assert min(durations) >= 30
                return
            if time.monotonic() > deadline:
                raise RuntimeError(str(statuses))
        time.sleep(1)


if __name__ == "__main__":
    import sys

    if len(sys.argv) == 1:
        run()
    else:
        verify(sys.argv[1])
