"""Local-only browser and policy regression. Uses one fictional account."""

import secrets
import subprocess
import time
import uuid
from datetime import UTC, datetime

from playwright.sync_api import sync_playwright

from scripts.probe import BASE, launch, login


def verify():
    assert BASE == "http://127.0.0.1:8080"
    with sync_playwright() as pw:
        browser = launch(pw)
        page = browser.new_page()
        login(page, uuid.uuid4().hex + "@example.test", secrets.token_urlsafe())
        api = page.request
        assert api.fetch(BASE + "/api/jobs", method="DELETE").status == 405
        assert api.get(BASE + "/.hidden").status == 403
        assert api.post(BASE + "/api/login", data={"test": "a" * 9000}).status == 413
        print(datetime.now(UTC), "method 405, dot path 403, auth size 413", flush=True)
        for i in range(10):
            response = api.post(
                BASE + "/api/generate",
                headers={"Idempotency-Key": str(uuid.uuid4())},
                data={
                    "title": f"Fictional case {i}",
                    "description": "Synthetic notebook",
                },
            )
            assert response.status == 202, response.status
            if i == 0:
                job = response.json()["job_id"]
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
                        job,
                    ],
                    check=True,
                )
        for _ in range(70):
            if api.get(BASE + "/api/jobs/" + job).json()["status"] == "failed":
                break
            time.sleep(2)
        assert api.get(BASE + "/api/me").json()["available"] == 1
        response = api.post(
            BASE + "/api/jobs/" + job + "/retry",
            headers={"Idempotency-Key": str(uuid.uuid4())},
            data={},
        )
        assert response.status == 202, response.status
        page.reload()
        page.locator('nav a[href="#jobs"]').press("Enter")
        page.get_by_text("Next", exact=True).press("Enter")
        page.get_by_text("Page 2 · 11 records", exact=True).wait_for()
        page.locator("#filter").select_option("failed")
        page.get_by_text("Page 1 · 1 record", exact=True).wait_for()
        page.get_by_text("Fictional case 0", exact=True).first.wait_for()
        print(
            datetime.now(UTC),
            "keyboard history, second page, failed filter and retry accepted",
            flush=True,
        )
        for _ in range(30):
            x = api.get(BASE + "/api/me").json()
            if x["consumed"] == 10:
                break
            time.sleep(2)
        assert (x["consumed"], x["available"], x["reserved"]) == (10, 0, 0)
        print(
            datetime.now(UTC),
            "10 consumed, 0 available, 0 reserved, 11 orders",
            flush=True,
        )
        browser.close()


if __name__ == "__main__":
    verify()
