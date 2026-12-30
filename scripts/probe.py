"""Assessment-only synthetic browser journey. Logs no credentials or form data."""

import json
import os
import secrets
import time
from pathlib import Path
from urllib.parse import urlsplit
from uuid import uuid4

from playwright.sync_api import Error as BrowserError
from playwright.sync_api import sync_playwright
from prometheus_client import Gauge, start_http_server


def launch(playwright):
    return playwright.chromium.launch(
        executable_path=os.getenv("CHROMIUM_PATH"),
        channel=os.getenv("PLAYWRIGHT_CHANNEL"),
        headless=True,
    )


def login(page, email, password, register=True):
    page.goto(BASE + ("/#register" if register else "/#login"))
    page.locator('[name="email"]').fill(email)
    page.locator('[name="password"]').fill(password)
    page.locator("#auth button").click()
    page.locator('a[href="#studio"]').first.wait_for()


def submit(page, title="Fictional journey bottle"):
    page.locator('nav a[href="#studio"]').click()
    page.locator("[name=mode]").select_option("simulation")
    page.locator("[name=title]").fill(title)
    page.locator("[name=description]").fill("A fictional green flask for a trail walk.")
    with page.expect_response(lambda r: r.url == BASE + "/api/generate") as response:
        page.locator("#generate button[type=submit]").click()
    if response.value.status != 202:
        raise RuntimeError("submission rejected")
    job_id = response.value.json()["job_id"]
    page.locator("[data-status]").first.wait_for()
    if page.url != BASE + "/#jobs/" + job_id:
        raise RuntimeError("status mismatch")
    return response.value


def drill(route):
    # Only this isolated browser sees the bad asset. CSP still applies.
    response = route.fetch()
    source = response.text()
    original = 'api("generate",body,key)'
    if original not in source:
        route.abort()
        return
    corrupted = source.replace(
        original,
        'fetch("http://localhost:8000/api/generate",{method:"POST",body:JSON.stringify(body)})',
    )
    route.fulfill(response=response, body=corrupted)


BASE = os.getenv("BASE_URL", "http://127.0.0.1:8080").rstrip("/")
if urlsplit(BASE).hostname not in {"edge", "localhost", "127.0.0.1"}:
    raise ValueError("Assessment checks require a local target")


def main():
    ok = Gauge("journey_ok", "Browser accepted a generation and showed its job")
    last = Gauge("journey_checked_seconds", "Unix time of last completed check")
    start_http_server(9100)
    remaining = 0
    while True:
        start = time.monotonic()
        fault = Path("/tmp/drill").is_file()
        try:
            with sync_playwright() as pw:
                browser = launch(pw)
                page = browser.new_page()
                page.set_default_timeout(10000)
                if fault:
                    page.route("**/app.js", drill)
                register = remaining == 0
                if register:
                    email = f"monitor-{uuid4().hex}@example.test"
                    password = secrets.token_urlsafe()
                login(page, email, password, register)
                if register:
                    remaining = 10
                remaining -= 1
                submit(page)
                page.locator("#out").click()
                page.locator("#auth").wait_for()
                browser.close()
            status = "ok"
            ok.set(1)
        except (BrowserError, KeyError, OSError, RuntimeError, ValueError) as exc:
            status = type(exc).__name__
            ok.set(0)
        last.set_to_current_time()
        print(
            json.dumps(
                {
                    "event": "journey",
                    "time": time.time(),
                    "drill": fault,
                    "status": status,
                }
            ),
            flush=True,
        )
        time.sleep(max(1, 45 - (time.monotonic() - start)))


if __name__ == "__main__":
    main()
