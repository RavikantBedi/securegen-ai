"""Capture selected evidence from real files with the local browser."""

import json
from pathlib import Path

from playwright.sync_api import sync_playwright

base = Path("docs/evidence").resolve()


def load_rows():
    rows = []
    for run in ("baseline", "optimized", "v2-wave"):
        doc = json.loads((base / (run + ".json")).read_text())
        metrics = doc["metrics"]
        values = {k: v["values"] for k, v in metrics.items()}
        rows.append(
            [
                run,
                doc["timestamp"],
                values["accepted"]["count"],
                values["settled"]["count"],
                round(values["submission_ms"]["p(95)"], 2),
                round(values["completion_ms"]["p(95)"] / 1000, 2),
                values["http_req_failed"]["rate"],
            ]
        )
    return rows


if __name__ == "__main__":
    with sync_playwright() as browser:
        chrome = browser.chromium.launch()
        page = chrome.new_page(viewport={"width": 1350, "height": 510})
        page.set_content("""<!doctype html><title>Local verification</title>
<style>
body {font:18px system-ui;color:#143d37;margin:58px;background:#f2f6f4}
table {width:100%;border-collapse:collapse;background:white}
td,th {text-align:left;padding:19px;border-bottom:1px solid #a4c7bf}
th {background:#103d35;color:white}p {color:#44675e}
</style>
<p>SECUREGEN AI &nbsp; / &nbsp; LOCAL ASSESSMENT</p>
<h1>Simulation · k6 submission and settlement</h1>
<table><thead><tr><th>Run</th><th>Finished UTC</th><th>Accepted</th><th>Settled</th>
<th>Submit p95 ms</th><th>End p95 s</th><th>HTTP error rate</th></tr></thead><tbody></tbody></table>
<p>Sources · docs/evidence/{baseline, optimized, v2-wave}.json &nbsp; / &nbsp; 50 fictional users per run</p>""")
        page.evaluate(
            """rows=>rows.forEach(row=>{
            const tr=document.querySelector('tbody').insertRow();
            row.forEach(value=>tr.insertCell().textContent=value)
        })""",
            load_rows(),
        )
        page.screenshot(path=base / "performance.png", full_page=True)
        for stem in (
            "privileges-before",
            "privileges-after",
            "ai-headline-before",
            "ai-headline-after",
        ):
            ext = ".txt" if stem.startswith("privileges") else ".jsonl"
            page.goto(
                (base / (stem + ext)).as_uri()
            ) if ext == ".txt" else page.set_content("<pre></pre>")
            if ext != ".txt":
                page.locator("pre").first.evaluate(
                    "(node,data)=>node.textContent=data",
                    (base / (stem + ext)).read_text(),
                )
            page.add_style_tag(
                content="pre {font-size:16px;white-space:pre-wrap; padding:24px}"
            )
            page.locator("pre").first.screenshot(path=base / (stem + ".png"))
        chrome.close()
