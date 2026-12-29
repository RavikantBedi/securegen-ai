"""Run serially in an isolated assessment stack. Only synthetic generated images."""

import argparse
import base64
import json
import os
import secrets
import subprocess
import time
import uuid
from datetime import UTC, datetime
from pathlib import Path
from tempfile import TemporaryDirectory

import httpx

from backend.ai import inspect_video, validate_draft
from scripts.test_vision_inference import fixture

products = ["Coffee mug", "Water bottle", "Headphones", "Backpack", "Notebook"]


def verify(kind, offline=False):
    base = os.getenv("AI_TEST_BASE", "http://edge:8080")
    if base not in {"http://edge:8080", "http://127.0.0.1:8080"}:
        raise ValueError("Assessment edge only")
    c = httpx.Client(base_url=base, trust_env=False, timeout=15)
    auth = {
        "email": uuid.uuid4().hex + "@example.test",
        "password": secrets.token_urlsafe(25),
    }
    for action in ["register", "login"]:
        c.post("/api/" + action, json=auth).raise_for_status()

    def get(url):
        for attempt in range(5):
            try:
                response = c.get("/api/" + url)
                if response.status_code not in (502, 503, 504) or attempt == 4:
                    return response.raise_for_status().json()
            except httpx.TransportError:
                if attempt == 4:
                    raise
            time.sleep(2)

    before = get("me")
    assert before["ai_enabled"]
    data = {
        "mode": "ai",
        "title": kind,
        "description": "Fictional sample for evaluation",
        "image": base64.b64encode(fixture(kind)).decode(),
        "settings": {"aspect": "1:1"},
    }
    start = time.monotonic()

    def emit(**payload):
        print(
            json.dumps(
                dict(
                    product=kind,
                    at=datetime.now(UTC).isoformat(),
                    elapsed=round(time.monotonic() - start, 3),
                    **payload,
                )
            ),
            flush=True,
        )

    accepted = c.post(
        "/api/generate", headers={"Idempotency-Key": str(uuid.uuid4())}, json=data
    ).raise_for_status()
    assert accepted.status_code == 202
    jid = accepted.json()["job_id"]
    emit(status="accepted", job=jid)
    url = "jobs/" + jid
    last = None
    while time.monotonic() - start < 1300:
        job = get(url)
        stage = job["stage"]
        if stage != last:
            emit(stage=stage, attempt=job["attempts"])
            last = stage
        if job["status"] == "review":
            assert not offline
            draft = validate_draft(job["script"])
            draft["storyboard"]["scenes"][2]["headline"] = "Explore the collection"
            emit(validated=True, scenes=len(draft["storyboard"]["scenes"]))
            c.post(
                "/api/" + url + "/approve", json={"script": draft}
            ).raise_for_status()
        if job["status"] in ["failed", "succeeded"]:
            break
        time.sleep(2)
    assert job["status"] == ("failed" if offline else "succeeded")
    if not offline:
        with TemporaryDirectory() as folder:
            path = Path(folder) / "video.mp4"
            path.write_bytes(c.get("/api/" + url + "/video").raise_for_status().content)
            emit(**inspect_video(path, (720, 720), 15))
            subprocess.run(
                [
                    "ffmpeg",
                    "-nostdin",
                    "-v",
                    "error",
                    "-xerror",
                    "-i",
                    str(path),
                    "-f",
                    "null",
                    "-",
                ],
                check=True,
                timeout=45,
            )
            emit(decoded=True)
            assert (
                httpx.get(base + "/api/" + url + "/video", trust_env=False).status_code
                == 401
            )
    after = get("me")
    assert after["available"] == before["available"] - int(not offline)
    assert after["reserved"] == 0 and after["consumed"] == int(not offline)
    assert get("jobs")["items"][0]["id"] == jid
    ledger = [r["kind"] for r in get("credits/history")["items"] if r["job_id"] == jid]
    assert ledger == ["release" if offline else "consume", "reserve"]
    emit(
        ledger=ledger,
        available=after["available"],
        consumed=after["consumed"],
        reserved=after["reserved"],
    )
    if base == "http://edge:8080":
        metrics = (
            httpx.get("http://127.0.0.1:9101/metrics", trust_env=False)
            .raise_for_status()
            .text
        )
        emit(
            metrics=[
                r
                for r in metrics.splitlines()
                if r.startswith(
                    (
                        "ai_available ",
                        "ai_inferences_total",
                        "ai_tokens_total",
                        "ai_latency_seconds_sum",
                        "render_seconds_sum",
                        "render_failures_total ",
                    )
                )
            ]
        )
    c.post("/api/logout", json={}).raise_for_status()
    c.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--all", action="store_true")
    parser.add_argument("--offline", action="store_true")
    args = parser.parse_args()
    for product in products if args.all else products[:1]:
        verify(product, args.offline)
