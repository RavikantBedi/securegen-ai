"""Interactive local AI workflow with synthetic fixtures and no stored credentials."""

import json
import secrets
import time
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

from playwright.sync_api import sync_playwright

from scripts.probe import BASE, launch, login
from scripts.test_vision_inference import fixture

OUTPUT = Path("docs/evidence")
OUTPUT.mkdir(parents=True, exist_ok=True)


def run():
    if BASE != "http://127.0.0.1:8080":
        raise ValueError("Local assessment only")

    def account(page):
        login(page, uuid4().hex + "@example.test", secrets.token_urlsafe())

    with sync_playwright() as pw:
        browser = launch(pw)
        page = browser.new_page(viewport={"width": 1360, "height": 950})
        account(page)
        page.locator('nav a[href="#studio"]').click()
        page.locator("[name=mode]").select_option("ai")
        for name, text in {
            "title": "Fictional notebook",
            "description": "A blue spiral notebook",
            "audience": "Students",
            "objective": "Awareness",
            "cta": "Explore the collection",
            "platform": "Social media",
        }.items():
            page.locator(f"[name={name}]").fill(text)
        page.locator("[name=image]").set_input_files(
            {
                "name": "notebook.png",
                "mimeType": "image/png",
                "buffer": fixture("Notebook"),
            }
        )
        page.screenshot(path=OUTPUT / "ai-studio.png", full_page=True)
        start = time.monotonic()

        def emit(**fields):
            print(
                json.dumps(
                    {
                        "at": datetime.now(UTC).isoformat(),
                        "elapsed": round(time.monotonic() - start, 3),
                        **fields,
                    }
                ),
                flush=True,
            )

        with page.expect_response(BASE + "/api/generate") as submitted:
            page.locator("#generate button[type=submit]").click()
        assert submitted.value.status == 202
        jid = submitted.value.json()["job_id"]
        emit(job=jid, status=202, browser=browser.version)
        url = BASE + "/api/jobs/" + jid
        page.locator("#approve, [data-status=failed]").first.wait_for(timeout=1300000)
        assert page.locator("#approve").count() == 1
        emit(stage="review")
        assert page.locator('[name$=".headline"]').count() == 3
        page.locator('[name="storyboard.scenes.2.headline"]').fill(
            "Explore the collection"
        )
        page.screenshot(path=OUTPUT / "ai-review.png", full_page=True)
        with page.expect_response(url + "/approve") as approved:
            page.locator("#approve button").click()
        assert approved.value.ok
        emit(stage="approved")
        page.locator("video,[data-status=failed]").first.wait_for(timeout=240000)
        assert page.locator("video").count() == 1
        emit(stage="succeeded")
        video = page.locator("video")
        video.scroll_into_view_if_needed()
        video.evaluate("v => {v.muted=true;return v.play()}")
        # Check the element directly. A string predicate in wait_for_function
        # requires eval, which our application CSP intentionally blocks.
        deadline = time.monotonic() + 30
        while video.evaluate("v => v.currentTime") <= 1:
            if time.monotonic() >= deadline:
                raise TimeoutError("Video did not play in the browser")
            page.wait_for_timeout(100)
        media = video.evaluate(
            "v=>({elapsedVideo:v.currentTime,width:v.videoWidth,height:v.videoHeight,duration:v.duration})"
        )
        emit(**media)
        page.screenshot(path=OUTPUT / "ai-playback.png")
        assert (media["width"], media["height"], media["duration"]) == (1280, 720, 15)
        with page.expect_download() as downloaded:
            page.locator("a[download]").click()
        size = downloaded.value.path().stat().st_size
        assert size > 0
        account2 = browser.new_page()
        account(account2)
        forbidden = account2.request.get(url + "/video")
        emit(downloadBytes=size, otherUserStatus=forbidden.status)
        assert forbidden.status == 404
        balance = page.request.get(BASE + "/api/me").json()
        ledger = page.request.get(BASE + "/api/credits/history").json()
        assert [item["kind"] for item in ledger["items"] if item["job_id"] == jid] == [
            "consume",
            "reserve",
        ]
        assert page.request.get(BASE + "/api/jobs").json()["items"][0]["id"] == jid
        assert (
            balance["consumed"] == 1
            and balance["available"] == 9
            and balance["reserved"] == 0
        )
        emit(
            consumed=balance["consumed"],
            available=balance["available"],
            reserved=balance["reserved"],
        )
        browser.close()


if __name__ == "__main__":
    run()
