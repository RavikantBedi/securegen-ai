"""Measure a browser-only bad release and restoration on local Compose."""

import json
import subprocess
import time
from datetime import UTC, datetime
from pathlib import Path

import httpx
from playwright.sync_api import sync_playwright

out = Path("docs/evidence")
client = httpx.Client(trust_env=False)
prom = "http://127.0.0.1:9090"
am = "http://127.0.0.1:9093"
events = []
start = time.monotonic()


def log(event):
    record = {
        "utc": datetime.now(UTC).isoformat(),
        "elapsed": round(time.monotonic() - start, 2),
        "event": event,
    }
    print(record, flush=True)
    events.append(record)
    (out / "drill.json").write_text(json.dumps(events, indent=2))


def wait_for(predicate):
    deadline = time.monotonic() + 240
    while not predicate():
        if time.monotonic() > deadline:
            raise TimeoutError("No transition")
        time.sleep(2)


def healthy():
    data = client.get(prom + "/api/v1/query", params={"query": "journey_ok"}).json()[
        "data"
    ]["result"]
    return data and data[0]["value"][1] == "1"


def firing():
    return any(
        a["labels"]["alertname"] == "FrontendGenerationBroken"
        for a in client.get(am + "/api/v2/alerts").json()
    )


def flag(enable):
    subprocess.run(
        [
            "docker",
            "compose",
            "exec",
            "-T",
            "probe",
            "python",
            "-c",
            "from pathlib import Path; Path('/tmp/drill')."
            + ("touch()" if enable else "unlink(missing_ok=True)"),
        ],
        check=True,
    )


def screenshot(page, name):
    page.goto(am + "/#/alerts")
    page.wait_for_timeout(3500)
    page.screenshot(path=out / (name + ".png"), full_page=True)


def dashboard(page):
    base = "http://127.0.0.1:3000"
    password = next(
        s.split("=", 1)[1]
        for s in Path(".env").read_text().splitlines()
        if s.startswith("GRAFANA_PASSWORD=")
    )
    assert page.request.post(
        base + "/login", data={"user": "admin", "password": password}
    ).ok
    page.set_viewport_size({"width": 1660, "height": 1570})
    page.goto(base + "/d/studio/operations?from=now-15m&to=now")
    page.get_by_text("Worker heartbeat", exact=True).first.wait_for()
    page.locator("canvas").nth(11).wait_for()
    page.wait_for_timeout(6000)
    page.screenshot(path=out / "operations.png")


if __name__ == "__main__":
    import sys

    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 1680, "height": 1250})
        if "dashboard" not in sys.argv:
            wait_for(lambda: healthy() and not firing())
            try:
                flag(True)
                start = time.monotonic()
                log("Probe-only localhost destination enabled")
                wait_for(firing)
                assert (
                    client.get("http://127.0.0.1:8080/health/ready").status_code == 200
                )
                log("Alertmanager firing while API ready")
                screenshot(page, "firing")
            finally:
                flag(False)
                log("Restored")
            wait_for(lambda: healthy() and not firing())
            log("Browser healthy and Alertmanager resolved")
            screenshot(page, "resolved")
        dashboard(page)
        browser.close()
