"""Real local edge -> API -> Redis -> renderer -> private MP4, plus cancellation."""

import json
import os
import secrets
import sys
import time
from pathlib import Path
from uuid import uuid4

from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from probe import BASE, launch, login

OUT = Path(os.getenv("EVIDENCE", "tmp/video")) / "template"


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as pw:
        browser = launch(pw)
        page = browser.new_page(viewport={"width": 1440, "height": 980})
        page.set_default_timeout(15000)
        errors = []
        page.on("pageerror", lambda error: errors.append(type(error).__name__))

        def shot(name):
            assert not errors, errors
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            page.screenshot(path=OUT / (name + ".png"), full_page=True)

        def credit(available, reserved, consumed):
            me = page.request.get(BASE + "/api/me").json()
            assert (me["available"], me["reserved"], me["consumed"]) == (
                available,
                reserved,
                consumed,
            )

        def create(capture):
            page.locator('nav a[href="#studio"]').click()
            assert page.locator("[name=mode]").input_value() == "template"
            page.locator("#sample").click()
            page.locator("#photo").wait_for()
            page.locator("#photo").evaluate("img => img.decode()")
            if capture:
                shot("studio")
                page.set_viewport_size({"width": 390, "height": 844})
                shot("mobile")
                page.set_viewport_size({"width": 1440, "height": 980})
            with page.expect_response(BASE + "/api/generate") as created:
                page.locator("#generate button[type=submit]").click()
            assert created.value.status == 202, created.value.status
            job_id = created.value.json()["job_id"]
            page.wait_for_url(BASE + "/#jobs/" + job_id)
            page.locator("[data-status=processing]").wait_for(timeout=90000)
            return BASE + "/api/jobs/" + job_id, created.value

        login(page, f"preview-{uuid4().hex}@example.test", secrets.token_urlsafe())
        page.locator(".stats").first.wait_for()
        credit(10, 0, 0)
        shot("dashboard")
        path, _ = create(False)
        credit(9, 1, 0)
        peer = browser.new_page()
        login(peer, f"peer-{uuid4().hex}@example.test", secrets.token_urlsafe())
        assert peer.request.post(path + "/cancel", data={}).status == 404
        page.once("dialog", lambda dialog: dialog.accept())
        page.locator("#cancel").click()
        page.locator("[data-status=failed]").wait_for()
        assert page.request.post(path + "/cancel", data={}).status == 200
        assert page.request.get(path).json()["stage"] == "cancelled"
        credit(10, 0, 0)
        cancelled_id = path.split("/")[-1]
        shot("cancelled")

        path, response = create(True)
        job_id = response.json()["job_id"]
        replay = page.request.post(
            BASE + "/api/generate",
            data=response.request.post_data_json,
            headers={"Idempotency-Key": response.request.headers["idempotency-key"]},
        )
        assert replay.status == 202 and replay.json()["job_id"] == job_id
        credit(9, 1, 0)
        shot("processing")
        page.reload()
        page.locator("video,[data-status=failed]").first.wait_for(timeout=240000)
        job = page.request.get(path).json()
        assert job["status"] == "succeeded" and job["has_video"], job["stage"]
        assert job["request_id"] == response.headers["x-request-id"]
        assert page.request.post(path + "/cancel", data={}).status == 409
        credit(9, 0, 1)
        video = page.locator("video")
        video.evaluate("v => {v.muted = true; return v.play()}")
        deadline = time.monotonic() + 15
        while video.evaluate("v => v.currentTime") < 1:
            if time.monotonic() > deadline:
                raise TimeoutError("MP4 time did not advance")
            page.wait_for_timeout(100)
        metadata = video.evaluate(
            "v => {v.pause(); return [v.videoWidth,v.videoHeight,v.duration]}"
        )
        assert metadata == [1280, 720, 15], metadata
        shot("playback")
        with page.expect_download() as download:
            page.locator("a[download]").click()
        data = download.value.path().read_bytes()
        assert data[4:8] == b"ftyp"
        media = path + "/video"
        assert peer.request.get(media).status == 404
        part = page.request.get(media, headers={"Range": "bytes=0-31"})
        assert part.status == 206 and part.body() == data[:32]
        assert (
            page.request.get(media, headers={"Range": f"bytes={len(data)}-"}).status
            == 416
        )
        ledger = page.request.get(BASE + "/api/credits/history").json()["items"]
        for order, terminal in ((job_id, "consume"), (cancelled_id, "release")):
            assert [e["kind"] for e in ledger if e["job_id"] == order] == [
                terminal,
                "reserve",
            ]
        page.locator('nav a[href="#credits"]').click()
        page.get_by_text("Transactions", exact=True).wait_for()
        shot("credits")
        page.locator("#out").click()
        page.locator("#auth").wait_for()
        assert page.request.get(media).status == 401
        report = {
            "browser": browser.version,
            "job": job_id,
            "request_id": job["request_id"],
            "stages": job["events"],
            "video": metadata,
            "download_bytes": len(data),
            "byte_range": 206,
            "out_of_bounds": 416,
            "other_account_video": 404,
            "signed_out_video": 401,
            "other_account_cancel": 404,
            "cancel_after_success": 409,
            "cancelled_order": ["reserve", "release"],
            "completed_order": ["reserve", "consume"],
            "final_balance": {"available": 9, "reserved": 0, "consumed": 1},
        }
        (OUT / "journey.json").write_text(json.dumps(report, indent=2) + "\n")
        print(json.dumps(report), flush=True)
        browser.close()


if __name__ == "__main__":
    main()
