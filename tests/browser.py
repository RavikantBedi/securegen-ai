"""Run with python tests/browser.py. EXTENDED=1 requires local Compose access."""

import json
import os
import secrets
import subprocess
import sys
import time
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from probe import BASE, launch, login, submit

OUT = Path(os.getenv("EVIDENCE", "docs/evidence/browser"))
EXTENDED = os.getenv("EXTENDED") == "1"


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    events = []
    email = f"studio-{uuid4().hex[:10]}@example.test"
    password = secrets.token_urlsafe()
    with sync_playwright() as pw:
        browser = launch(pw)
        context = browser.new_context(viewport={"width": 1440, "height": 940})
        page = context.new_page()
        page.set_default_timeout(15000)
        errors = []
        page.on("pageerror", lambda exc: errors.append(type(exc).__name__))
        network = []
        page.on(
            "response", lambda r: network.append({"url": r.url, "status": r.status})
        )

        def log(name, **values):
            events.append(
                {"at": datetime.now(UTC).isoformat(), "check": name, **values}
            )
            print(json.dumps(events[-1]), flush=True)
            (OUT / "journey.json").write_text(
                json.dumps(events, indent=2), encoding="utf-8"
            )

        def shot(name):
            assert not errors, errors
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            page.screenshot(path=OUT / f"{name}.png", full_page=True)
            log(name)

        def check_credit(available, reserved, consumed):
            me = page.request.get(BASE + "/api/me").json()
            balance = [me[k] for k in ("available", "reserved", "consumed")]
            assert balance == [available, reserved, consumed], balance
            log("credit", available=available, reserved=reserved, consumed=consumed)

        page.goto(BASE + "/#register")
        page.locator("#auth").wait_for()
        shot("register")
        login(page, email, password)
        page.locator(".stats").wait_for()
        check_credit(10, 0, 0)
        shot("dashboard")
        page.locator('nav a[href="#studio"]').click()
        page.locator("[name=mode]").select_option("simulation")
        page.locator("[name=title]").fill("Fictional journey bottle")
        page.locator("[name=description]").fill(
            "A fictional green flask for a trail walk."
        )
        shot("studio")
        start = time.monotonic()
        response = submit(page)
        job = response.json()["job_id"]
        path = BASE + "/api/jobs/" + job
        log(
            "accepted",
            job=job,
            state=response.json()["status"],
            request_id=response.headers.get("x-request-id"),
        )
        if page.locator('[data-status="queued"]').is_visible():
            shot("queued")
        duplicate = page.request.post(
            BASE + "/api/generate",
            data=response.request.post_data_json,
            headers={"Idempotency-Key": response.request.headers["idempotency-key"]},
        )
        assert duplicate.status == 202 and duplicate.json()["job_id"] == job
        check_credit(9, 1, 0)
        page.locator('[data-status="processing"]').wait_for(timeout=120000)
        shot("processing")
        page.reload()
        page.locator('[data-status="processing"]').wait_for()
        page.close()
        page = context.new_page()
        page.on("pageerror", lambda exc: errors.append(type(exc).__name__))
        page.on(
            "response", lambda r: network.append({"url": r.url, "status": r.status})
        )
        time.sleep(3)
        page.goto(BASE + "/#jobs/" + job)
        page.locator('[data-status="succeeded"]').wait_for(timeout=120000)
        elapsed = time.monotonic() - start
        assert elapsed >= 30
        log("completed", seconds=round(elapsed, 2))
        shot("completed")
        check_credit(9, 0, 1)
        page.locator('nav a[href="#credits"]').click()
        page.get_by_text("Transactions").wait_for()
        shot("credits")
        page.locator("#out").click()
        page.locator("#auth").wait_for()
        assert page.request.get(path).status == 401
        login(page, email, password, False)
        page.locator('nav a[href="#jobs"]').click()
        page.locator(".entry").first.wait_for()
        page.reload()
        page.locator(f'a[href="#jobs/{job}"]').wait_for()
        shot("history")
        page.set_viewport_size({"width": 390, "height": 844})
        shot("mobile")
        page.set_viewport_size({"width": 1440, "height": 940})
        other = browser.new_page()
        login(other, "peer-" + uuid4().hex + "@example.test", secrets.token_urlsafe())
        assert other.request.get(path).status == 404
        assert other.request.get(path + "/video").status == 404
        assert other.request.get(BASE + "/api/admin").status == 403
        other.goto(BASE + "/#jobs/" + job)
        other.get_by_text("Job unavailable.").wait_for()
        other.screenshot(path=OUT / "isolation.png")
        other.close()
        log("isolation", job=404, video=404, admin=403, signed_out=401)
        if EXTENDED:
            failed = submit(page, "Fictional recovery test").json()["job_id"]
            subprocess.run(
                [
                    "docker",
                    "compose",
                    "exec",
                    "-T",
                    "api",
                    "python",
                    "-m",
                    "backend.fault",
                    failed,
                ],
                check=True,
            )
            check_credit(8, 1, 1)
            page.locator('[data-status="failed"]').wait_for(timeout=240000)
            shot("failed")
            check_credit(9, 0, 1)
            detail = page.request.get(BASE + "/api/jobs/" + failed).json()
            assert detail["attempts"] >= 2
            log("permanent failure", attempts=detail["attempts"], job=failed)
            page.locator('nav a[href="#credits"]').click()
            page.get_by_text("Transactions").wait_for()
            shot("released")
            subprocess.run(
                [
                    "docker",
                    "compose",
                    "run",
                    "--rm",
                    "--no-deps",
                    "migrate",
                    "python",
                    "-m",
                    "backend.admin",
                    email,
                ],
                check=True,
            )
            login(page, email, password, False)
            page.locator('nav a[href="#admin"]').click()
            page.get_by_text("Operations").wait_for()
            shot("admin")
        assert all(r["url"].startswith(BASE + "/") for r in network)
        (OUT / "network.json").write_text(
            json.dumps(network, indent=2), encoding="utf-8"
        )
        log("passed", extended=EXTENDED, browser=browser.version)
        browser.close()


if __name__ == "__main__":
    main()
